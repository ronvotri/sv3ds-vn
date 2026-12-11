using System.Reflection;
using System.Runtime.Loader;
using System.Text.Json;

class EmptyServices : IServiceProvider { public object GetService(Type t) => null; }
class Program {
 static Assembly monogame;
 static void Raw(string path,string output) {
  byte[] input=File.ReadAllBytes(path);
  if(input.Length<10 || input[0]!=88 || input[1]!=78 || input[2]!=66)throw new Exception("Invalid XNB");
  Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(output)));
  if((input[5]&0xc0)==0){File.WriteAllBytes(output,input);return;}
  if((input[5]&0xc0)!=0x80)throw new Exception("Unsupported XNB compression");
  int expected=BitConverter.ToInt32(input,10);using var source=new MemoryStream(input);source.Position=14;
  Type t=monogame.GetType("MonoGame.Framework.Utilities.LzxDecoderStream");
  using var decoder=(Stream)Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,new object[]{source,expected,input.Length-14},null);
  using var body=new MemoryStream();decoder.CopyTo(body);if(body.Length!=expected)throw new Exception("Decompression mismatch");
  byte[] result=new byte[10+expected];Array.Copy(input,result,10);result[5]&=0x3f;
  BitConverter.GetBytes(result.Length).CopyTo(result,6);body.ToArray().CopyTo(result,10);File.WriteAllBytes(output,result);
 }
 static int Main(string[] argv) {
  try {
   if(argv.Length<5 || argv[0]!="--game-root")throw new Exception("Expected --game-root PC_FOLDER command args");
   string game=Path.GetFullPath(argv[1]);string[] args=argv.Skip(2).ToArray();
   AssemblyLoadContext.Default.Resolving+=(context,name)=>{
    string file=Path.Combine(game,Path.GetFileName(name.Name)+".dll");
    return File.Exists(file)?context.LoadFromAssemblyPath(file):null;
   };
   // These libraries are read from the user's own PC installation. They are
   // deliberately neither referenced at build time nor distributed with us.
   monogame=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(game,"MonoGame.Framework.dll"));
   AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(game,"StardewValley.GameData.dll"));
   if(args[0]=="raw"){Raw(args[1],args[2]);return 0;}
   if(args[0]=="raw-batch"){
    foreach(string name in JsonSerializer.Deserialize<string[]>(File.ReadAllText(args[2])))
     Raw(Path.Combine(args[1],name+".xnb"),Path.Combine(args[3],name+".xnb"));
    return 0;
   }
   Type type=monogame.GetType("Microsoft.Xna.Framework.Content.ContentManager");
   using var manager=(IDisposable)Activator.CreateInstance(type,new object[]{new EmptyServices(),Path.GetFullPath(args[1])});
   MethodInfo load=type.GetMethods().Single(m=>m.Name=="Load" && m.IsGenericMethodDefinition).MakeGenericMethod(typeof(object));
   Directory.CreateDirectory(args[3]);var results=new List<object>();bool failed=false;
   var options=new JsonSerializerOptions{WriteIndented=true,IncludeFields=true};
   foreach(string asset in JsonSerializer.Deserialize<string[]>(File.ReadAllText(args[2]))) {
    try {
     object value=load.Invoke(manager,new object[]{asset});string path=Path.Combine(args[3],asset+".json");Directory.CreateDirectory(Path.GetDirectoryName(path));
     File.WriteAllText(path,JsonSerializer.Serialize(value,value.GetType(),options));results.Add(new{asset,success=true,type=value.GetType().FullName});
    }catch(Exception e){failed=true;Exception cause=e.InnerException??e;results.Add(new{asset,success=false,error=cause.GetType().Name+": "+cause.Message});}
   }
   File.WriteAllText(Path.Combine(args[3],"export-report.json"),JsonSerializer.Serialize(results,options));
   Console.WriteLine("Exported "+results.Count+" candidates");return failed?2:0;
  } catch(Exception e){Console.Error.WriteLine(e.Message);return 1;}
 }
}
