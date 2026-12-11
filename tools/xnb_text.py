"""Write uncompressed XNB text collections; never mutate source files."""
import struct

def varint(n):
    if not 0 <= n < 2**31: raise ValueError('Invalid 7-bit integer')
    out=bytearray()
    while n>=128: out.append((n&127)|128); n>>=7
    out.append(n); return bytes(out)

def string(value):
    if not isinstance(value,str) or '\0' in value: raise ValueError('Invalid text')
    raw=value.encode('utf-8'); return varint(len(raw))+raw

def encode(value, integer_keys=False):
    """Only string dictionaries / int dictionaries / string lists are supported."""
    system=lambda name: name+', mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089'
    base='Microsoft.Xna.Framework.Content.'
    string_reader=base+'StringReader'
    if isinstance(value,dict):
        key=system('System.Int32' if integer_keys else 'System.String')
        root=base+'DictionaryReader`2[['+key+'],['+system('System.String')+']]'
        readers=[root,base+'Int32Reader',string_reader] if integer_keys else [root,string_reader]
    elif isinstance(value,list):
        readers=[base+'ListReader`1[['+system('System.String')+']]',string_reader]
    else: raise ValueError('Unsupported root type')
    body=varint(len(readers))+b''.join(string(r)+struct.pack('<I',0) for r in readers)+b'\0\1'
    body+=struct.pack('<I',len(value))
    if isinstance(value,dict):
        for key,text in value.items():
            body+=struct.pack('<i',int(key)) if integer_keys else b'\2'+string(key)
            body+=varint(3 if integer_keys else 2)+string(text)
    else:
        for text in value: body+=b'\2'+string(text)
    return b'XNBw\5\1'+struct.pack('<I',10+len(body))+body

def texture_rgba(width,height,pixels):
    """XNA Color texture, one mip. Input uses RGBA bytes; intended for local font alpha atlases."""
    if not 1<=width<=4096 or not 1<=height<=4096 or len(pixels)!=width*height*4:
        raise ValueError('Invalid RGBA texture')
    reader='Microsoft.Xna.Framework.Content.Texture2DReader, Microsoft.Xna.Framework.Graphics, Version=4.0.0.0, Culture=neutral, PublicKeyToken=842cf8be1de50553'
    body=b'\1'+string(reader)+struct.pack('<I',0)+b'\0\1'
    body+=struct.pack('<5I',0,width,height,1,len(pixels))+pixels
    return b'XNBw\5\1'+struct.pack('<I',10+len(body))+body

class Reader:
    def __init__(self,data): self.data=data; self.offset=0
    def take(self,n):
        if n<0 or self.offset+n>len(self.data): raise ValueError('Truncated XNB')
        result=self.data[self.offset:self.offset+n]; self.offset+=n; return result
    def integer(self): return struct.unpack('<i',self.take(4))[0]
    def varint(self):
        n=0
        for shift in range(0,35,7):
            b=self.take(1)[0];n|=(b&127)<<shift
            if not b&128: return n
        raise ValueError('Invalid 7-bit integer')
    def string(self): return self.take(self.varint()).decode('utf-8')

def decode(raw):
    if raw[:3]!=b'XNB' or len(raw)<10 or raw[5]&0xc0: raise ValueError('Expected uncompressed XNB')
    if struct.unpack_from('<I',raw,6)[0]!=len(raw): raise ValueError('Invalid XNB size')
    r=Reader(raw);r.offset=10; readers=[]
    for _ in range(r.varint()): readers.append(r.string()); r.integer()
    if r.varint()!=0: raise ValueError('Shared resources unsupported')
    index=r.varint()
    if not 1<=index<=len(readers): raise ValueError('Invalid root reader')
    root=readers[index-1]; count=r.integer()
    if not 0<=count<=1000000: raise ValueError('Invalid entry count')
    def text():
        i=r.varint()
        if not 1<=i<=len(readers) or 'StringReader' not in readers[i-1]: raise ValueError('Expected string reader')
        return r.string()
    if 'DictionaryReader' in root:
        intkeys='System.Int32' in root; result={}
        for _ in range(count):
            k=str(r.integer()) if intkeys else text()
            if k in result: raise ValueError('Duplicate key')
            result[k]=text()
    elif 'ListReader' in root: result=[text() for _ in range(count)]
    else: raise ValueError('Unsupported text collection')
    if r.offset!=len(raw): raise ValueError('Trailing XNB data')
    return result
