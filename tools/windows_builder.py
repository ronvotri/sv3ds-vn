"""One-button Windows builder. Distribute tools only, never the user's game/mod.

Headless mode exercises exactly the same pipeline as the GUI for release checks.
"""
from pathlib import Path
import argparse,contextlib,hashlib,json,os,queue,re,shutil,subprocess,sys,tempfile,threading,uuid
import prepare_candidate,prepare_graphics,prepare_native_ui,extract_native_ui,audit_translation
from patch_dialogue_fraction import patch as fractional_patch

PIN=prepare_native_ui.PIN
VERSION='1.0.1'
UPSTREAM='https://github.com/gonzalo-araoz/SV3DS-releases/releases/download/v0.1.212/sdv3ds.3dsx'

def support_root():
 if getattr(sys,'frozen',False):return Path(sys.executable).resolve().parent/'Support'
 return Path(__file__).resolve().parents[1]/'work/windows-builder/Support'

def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as stream:
  for data in iter(lambda:stream.read(1024*1024),b''):h.update(data)
 return h.hexdigest()

def checked_tree(base,rows,label):
 for row in rows:
  rel=Path(row['file'])
  if rel.is_absolute() or '..' in rel.parts:raise ValueError('Manifest path is unsafe')
  file=base/rel
  if not file.is_file() or digest(file)!=row['sha256']:
   raise ValueError(f'{label} không đúng bản được hỗ trợ: {row["file"]}')

def game_root(path):
 p=Path(path).expanduser().resolve()
 if p.name.lower()=='content':p=p.parent
 if not (p/'Content/Data/Objects.xnb').is_file():raise ValueError('Chọn thư mục cài game PC có chứa Content/Data/Objects.xnb.')
 return p

def mod_root(path):
 p=Path(path).expanduser().resolve()
 def valid(folder):
  try:return bool(re.search(r'"UniqueID"\s*:\s*"Kou\.ViethoaSV"',(folder/'manifest.json').read_text(encoding='utf-8-sig')))
  except (OSError,ValueError):return False
 if valid(p):return p
 candidates=[f for f in p.iterdir() if f.is_dir() and valid(f)] if p.is_dir() else []
 if len(candidates)==1:return candidates[0]
 raise ValueError('Chọn thư mục bộ dịch Kou & Luxanna có manifest.json, content.json và assets.')

def auto_game():
 roots=[]
 for letter in 'CDEFGHIJ':
  roots.extend([Path(f'{letter}:/SteamLibrary/steamapps/common/Stardew Valley'),Path(f'{letter}:/Steam/steamapps/common/Stardew Valley')])
 for key in ['ProgramFiles(x86)','ProgramFiles']:
  if os.environ.get(key):roots.append(Path(os.environ[key])/'Steam/steamapps/common/Stardew Valley')
 for root in roots:
  if (root/'Content/Data/Objects.xnb').is_file():return str(root)
 return ''

def auto_mod():
 downloads=Path.home()/'Downloads'
 for folder in [downloads/'Stardew Valley Viethoa',*downloads.glob('*Stardew*')]:
  try:return str(mod_root(folder))
  except (OSError,ValueError):pass
 return ''

def run_module(module,args,log):
 previous=sys.argv;sys.argv=[module.__file__,*map(str,args)]
 try:
  with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):module.main()
 finally:sys.argv=previous

def download_port(destination):
 # Windows validates TLS with its system certificate store. No certificate
 # bypass, credential handling, SDK install, or execution-policy changes.
 target=str(destination).replace("'","''")
 script=("$ErrorActionPreference='Stop'; "
  "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; "
  f"Invoke-WebRequest -UseBasicParsing -Uri '{UPSTREAM}' -OutFile '{target}' -TimeoutSec 90")
 import base64
 encoded=base64.b64encode(script.encode('utf-16le')).decode('ascii')
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',encoded],capture_output=True,
                  creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=110)
 if r.returncode:raise RuntimeError('Không tải được port gốc. Mở mục tùy chọn và chọn sdv3ds.3dsx gốc v0.1.212 tải từ trang tác giả.')

def build(game,mod,output,upstream=None,progress=lambda n,s:None,keep_work=False):
 support=support_root();game=game_root(game);mod=mod_root(mod);output=Path(output).expanduser().resolve()
 if output.exists():raise ValueError('Thư mục kết quả đã tồn tại. Chọn tên mới để không ghi đè dữ liệu.')
 if output.is_relative_to(game) or output.is_relative_to(mod):raise ValueError('Đặt kết quả ngoài thư mục game và bộ dịch gốc.')
 content_size=sum(p.stat().st_size for p in (game/'Content').rglob('*') if p.is_file())
 probe=output.parent
 while not probe.exists():probe=probe.parent
 if shutil.disk_usage(probe).free<content_size+300*1024*1024:
  raise ValueError('Ổ chứa kết quả không đủ trống. Chuyển cả bộ công cụ sang ổ còn ít nhất 2 GB rồi chạy lại.')
 meta=support/'metadata';bridge=support/'bridge/ContentBridge.exe'
 if not bridge.is_file():raise ValueError('Thiếu Support. Hãy giải nén cả bộ công cụ, không lấy riêng EXE.')
 progress(2,'Kiểm tra game PC và bộ dịch…')
 lock=json.loads((meta/'input-lock.json').read_text(encoding='utf-8'))
 checked_tree(game,json.loads((meta/'bridge-input-lock.json').read_text()),'Game PC')
 checked_tree(mod,lock['translation'],'Bộ dịch')
 cache=Path(os.environ['SV3DS_BUILDER_CACHE']) if os.environ.get('SV3DS_BUILDER_CACHE') else Path(os.environ.get('LOCALAPPDATA',tempfile.gettempdir()))/'SV3DS-VN-Builder'
 jobs=cache/'jobs';jobs.mkdir(parents=True,exist_ok=True);job=jobs/uuid.uuid4().hex;job.mkdir()
 work=job/'work';work.mkdir();(job/'reference').mkdir();shutil.copytree(meta,job/'metadata')
 old_root=os.environ.get('SV3DS_TOOL_ROOT');os.environ['SV3DS_TOOL_ROOT']=str(job)
 logpath=job/'LOG.txt';finished=False
 try:
  with logpath.open('w',encoding='utf-8') as log:
   log.write(f'SV3DS-VN {VERSION}\nSV3DS 0.1.212; PC 1.6.15; Kou.ViethoaSV 1.6.1\n')
   progress(6,'Chuẩn bị bản port chính thức…')
   port=Path(upstream).resolve() if upstream else cache/'sdv3ds-0.1.212.3dsx'
   if not upstream and not port.exists():download_port(port)
   if not port.is_file() or digest(port)!=PIN:raise ValueError('File port không đúng sdv3ds.3dsx gốc v0.1.212. Không dùng file đã vá hoặc bản khác.')
   shutil.copy2(port,job/'reference/sdv3ds.3dsx')
   def bridge_run(args,allow_missing=False):
    r=subprocess.run([str(bridge),'--game-root',str(game),*map(str,args)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                     creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    log.write(r.stdout.decode('utf-8',errors='replace'));log.flush()
    if r.returncode and not (allow_missing and r.returncode==2):raise RuntimeError('Không đọc được dữ liệu PC. Xem LOG.txt; đầu vào có thể không đúng phiên bản.')
   progress(14,'Đọc văn bản gốc…')
   bridge_run(['batch',game/'Content',meta/'original-targets.json',work/'original-export'])
   checked_tree(work/'original-export',lock['original_exports'],'Dữ liệu PC')
   progress(24,'Đọc bộ dịch của bạn…')
   bridge_run(['batch',mod/'assets/Content',meta/'translation-targets.json',work/'translation-export'])
   bridge_run(['batch',game/'Content',meta/'ru-targets.json',work/'original-ru-export'],True)
   progress(34,'Ghép văn bản, giữ nguyên dữ liệu gameplay…')
   run_module(audit_translation,['--original',work/'original-export','--translation',work/'translation-export','--fonts',mod/'assets/Content/Fonts/Font-Vi','--out',work/'audit'],log)
   overlay=work/'overlay'
   run_module(prepare_candidate,['--original',work/'original-export','--translation',work/'translation-export','--mod',mod,'--output',overlay],log)
   progress(44,'Ghép font và các ảnh có chữ…')
   bridge_run(['raw-batch',mod/'assets/Content',meta/'all-xnb-targets.json',work/'raw-mod-assets'])
   for name in ['Intro','jojacorps','TitleButtons']:
    bridge_run(['raw',game/f'Content/Minigames/{name}.xnb',work/(name+'-original-raw.xnb')])
   graphics=work/'graphics'
   run_module(prepare_graphics,['--output',graphics,'--font-dir',mod/'assets/Content/Fonts/Font-Vi'],log)
   shutil.copytree(graphics/'Minigames',overlay/'Minigames',dirs_exist_ok=True)
   progress(54,'Áp giao diện Việt và cỡ chữ hội thoại…')
   run_module(extract_native_ui,[],log);run_module(prepare_native_ui,[],log)
   native_report=json.loads((work/'native-ui-patch-report.json').read_text())
   patched,chat_report,_=fractional_patch((work/'sdv3ds-vn-experimental.3dsx').read_bytes(),native_report,1.6)
   # Validate the emitted text with the genuine PC content reader as well.
   files=json.loads((overlay/'EXPERIMENT-REPORT.json').read_text(encoding='utf-8'))['files']
   names=work/'verify-targets.json';names.write_text(json.dumps([r['file'].removesuffix('.xnb') for r in files]))
   bridge_run(['batch',overlay,names,work/'readback'])
   progress(65,'Tạo bộ chép thẻ riêng…')
   output.mkdir(parents=True);sd=output/'3ds';content=sd/'sdv3ds/Content'
   shutil.copytree(game/'Content',content,copy_function=shutil.copy2)
   for file in overlay.rglob('*'):
    if file.is_file() and file.suffix.lower() in ('.xnb','.fnt'):
     target=content/file.relative_to(overlay);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
   (sd/'sdv3ds.3dsx').write_bytes(patched)
   data=sd/'sdv3ds/data';data.mkdir(exist_ok=True);(data/'lang.txt').write_text('ru\n')
   # Force regeneration on a previously installed game as well. This marker
   # contains no save data; the port keeps save*.bin while rebuilding assets.
   (data/'version.txt').write_text('0\n')
   report=dict(tool_version=VERSION,upstream='0.1.212',upstream_sha256=PIN,
               game_data_bundled_with_tool=False,source_inputs_modified=False,user_saves_copied=False,
               native_ui=native_report['coverage'],chat_size=chat_report,
               note=f'{VERSION}: bảng giao diện đã dịch đủ; không đồng nghĩa đã chơi xuyên suốt toàn bộ game. Kết quả chứa dữ liệu của người dùng, không đăng lại.')
   (output/'THONG_TIN_BAN_TAO.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
   guide=('1. Chép thư mục 3ds trong bộ này vào gốc thẻ SD.\n'
          '2. Mở Homebrew Launcher -> sdv3ds.\n'
          '3. Chọn Tiếng Việt (ô Russian/Русский), bật âm thanh, bấm A.\n'
          '4. Cắm sạc, chờ game chuyển đổi dữ liệu.\n'
          f'Bản {VERSION} dùng Homebrew Launcher (3DSX), không cài bằng FBI.\n'
          'Không đăng lại bộ kết quả này: nó chứa dữ liệu game của bạn.\n')
   (output/'CHEP_VAO_THE.txt').write_text(guide,encoding='utf-8-sig')
   log.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n');log.flush()
  shutil.copy2(logpath,output/'LOG.txt');finished=True
  progress(100,f'Đã tạo xong bộ chép thẻ Việt hóa {VERSION}.')
  return output,report
 except Exception as e:
  raise RuntimeError(f'{e}\n\nLog: {logpath}') from e
 finally:
  if old_root is None:os.environ.pop('SV3DS_TOOL_ROOT',None)
  else:os.environ['SV3DS_TOOL_ROOT']=old_root
  # Remove only our own freshly created, bounded temporary job after success.
  if finished and not keep_work and job.parent.resolve()==jobs.resolve() and len(job.name)==32:
   shutil.rmtree(job)

def gui():
 import tkinter as tk
 from tkinter import ttk,filedialog,messagebox
 app=tk.Tk();app.title('Stardew 3DS Việt hóa — Tạo bộ chép thẻ');app.geometry('760x445');app.minsize(700,430)
 style=ttk.Style();style.configure('TLabel',font=('Segoe UI',10));style.configure('TButton',font=('Segoe UI',10));style.configure('Title.TLabel',font=('Segoe UI',18,'bold'))
 panel=ttk.Frame(app,padding=22);panel.pack(fill='both',expand=True)
 ttk.Label(panel,text='Tạo bộ chép thẻ Việt hóa',style='Title.TLabel').pack(anchor='w')
 ttk.Label(panel,text='Chọn game PC và bộ dịch. Công cụ làm phần còn lại.',wraplength=700).pack(anchor='w',pady=(4,13))
 game=tk.StringVar(value=auto_game());mod=tk.StringVar(value=auto_mod());port=tk.StringVar()
 def folder_row(label,var):
  ttk.Label(panel,text=label).pack(anchor='w');row=ttk.Frame(panel);row.pack(fill='x',pady=(3,9))
  ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True)
  def choose():
   result=filedialog.askdirectory(parent=app,title=label)
   if result:var.set(result)
  ttk.Button(row,text='Chọn…',command=choose,width=10).pack(side='right',padx=(8,0))
 folder_row('Game Stardew Valley PC',game);folder_row('Bộ dịch PC của Kou & Luxanna',mod)
 advanced=ttk.Frame(panel)
 def toggle():
  if advanced.winfo_manager():advanced.pack_forget()
  else:advanced.pack(fill='x',before=main_button,pady=3)
 def choose_port():
  result=filedialog.askopenfilename(parent=app,title='Chọn sdv3ds.3dsx gốc v0.1.212',filetypes=[('3DSX','*.3dsx')])
  if result:port.set(result)
 ttk.Button(panel,text='Nếu không tự tải được port gốc…',command=toggle).pack(anchor='w',pady=(0,8))
 ttk.Entry(advanced,textvariable=port).pack(side='left',fill='x',expand=True)
 ttk.Button(advanced,text='Chọn tệp…',command=choose_port).pack(side='right')
 updates=queue.Queue();state=tk.StringVar(value=f'Việt hóa {VERSION} • Không kèm game • Mở bằng Homebrew Launcher');bar=ttk.Progressbar(panel,maximum=100)
 def start():
  if not game.get() or not mod.get():messagebox.showinfo('Chọn nguồn','Chọn game PC và bộ dịch trước nhé.',parent=app);return
  base=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else support_root().parent
  out=base/'BO_CHEP_THE';index=2
  while out.exists():out=base/f'BO_CHEP_THE_{index}';index+=1
  main_button.config(state='disabled')
  game_path,mod_path,port_path=game.get(),mod.get(),port.get()
  def worker():
   try:
    result,report=build(game_path,mod_path,out,port_path or None,lambda n,s:updates.put(('progress',n,s)))
    updates.put(('done',result,report))
   except Exception as e:updates.put(('error',str(e)))
  threading.Thread(target=worker,daemon=True).start()
 def poll():
  try:
   while True:
    event=updates.get_nowait()
    if event[0]=='progress':bar['value']=event[1];state.set(event[2])
    elif event[0]=='error':
     main_button.config(state='normal');state.set('Chưa tạo xong. Nguồn gốc vẫn được giữ nguyên.');messagebox.showerror('Chưa tạo được',event[1],parent=app)
    else:
     main_button.config(state='normal');out=event[1];state.set(f'Xong: {out.name} — chép thư mục 3ds vào thẻ.')
     messagebox.showinfo(f'Đã tạo xong Việt hóa {VERSION}',f'Kết quả: {out}\n\nChép thư mục 3ds vào gốc thẻ SD.\nMở Homebrew Launcher -> sdv3ds.',parent=app);os.startfile(out)
  except queue.Empty:pass
  app.after(150,poll)
 main_button=ttk.Button(panel,text='TẠO BỘ CHÉP THẺ',command=start);main_button.pack(fill='x',pady=(3,12))
 bar.pack(fill='x');ttk.Label(panel,textvariable=state,wraplength=700).pack(anchor='w',pady=(7,0))
 poll();app.mainloop()

def main():
 p=argparse.ArgumentParser();p.add_argument('--game');p.add_argument('--translation');p.add_argument('--output');p.add_argument('--upstream');p.add_argument('--keep-work',action='store_true');args=p.parse_args()
 if args.game:
  result,report=build(args.game,args.translation,args.output,args.upstream,lambda n,s:print(f'{n}% {s}',flush=True),args.keep_work)
  print(json.dumps(dict(output=str(result),native_ui=report['native_ui']),ensure_ascii=False))
 else:gui()

if __name__=='__main__':main()
