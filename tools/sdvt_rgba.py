"""SDVT RGBA8 sparse 8x8 tiles, verified against the pinned native converter.

Header: magic, padded W/H, image W/H, format=0, sparse flag, two reserved bytes.
Sparse payload: present tiles in row order, followed by an image-tile bit mask.
Pixels inside a tile use Morton order and ABGR byte order.
"""
import struct
from PIL import Image

def morton(x,y):
 return (x&1)|((y&1)<<1)|((x&2)<<1)|((y&2)<<2)|((x&4)<<2)|((y&4)<<3)

def decode(data):
 magic,tw,th,w,h,fmt,sparse,res=struct.unpack_from('<4s4HBBH',data)
 if magic!=b'SDVT' or fmt!=0 or sparse not in (0,1):raise ValueError('Unsupported SDVT')
 if not 0<w<=tw or not 0<h<=th or tw%8 or th%8:raise ValueError('Bad dimensions')
 cols,rows=(w+7)//8,(h+7)//8;masksize=(cols*rows+7)//8
 payload=data[16:-masksize] if sparse else data[16:]
 mask=data[-masksize:] if sparse else None
 if len(payload)%256:raise ValueError('Truncated tile payload')
 pixels=bytearray(tw*th*4);offset=0
 for ty in range(th//8):
  for tx in range(tw//8):
   if sparse and (tx>=cols or ty>=rows or not mask[(ty*cols+tx)//8]&(1<<((ty*cols+tx)%8))):continue
   tile=payload[offset:offset+256];offset+=256
   if len(tile)!=256:raise ValueError('Missing tile')
   for y in range(8):
    for x in range(8):
     a=4*morton(x,y);b=4*((ty*8+y)*tw+tx*8+x);pixels[b:b+4]=tile[a:a+4][::-1]
 if offset!=len(payload):raise ValueError('Unexpected tile count')
 return Image.frombytes('RGBA',(tw,th),bytes(pixels)),(w,h),data[:16]

def encode(image,size=None):
 w,h=size or image.size;tw=1<<max(3,(w-1).bit_length());th=1<<max(3,(h-1).bit_length())
 if image.width>tw or image.height>th:raise ValueError('Image exceeds padded dimensions')
 padded=Image.new('RGBA',(tw,th));padded.paste(image,(0,0));raw=padded.tobytes();payload=bytearray()
 cols,rows=(w+7)//8,(h+7)//8;mask=bytearray((cols*rows+7)//8)
 for ty in range(rows):
  for tx in range(cols):
   tile=bytearray(256)
   for y in range(8):
    for x in range(8):
     a=4*morton(x,y);b=4*((ty*8+y)*tw+tx*8+x);tile[a:a+4]=raw[b:b+4][::-1]
   if any(tile):
    i=ty*cols+tx;mask[i//8]|=1<<(i%8);payload.extend(tile)
 return struct.pack('<4s4HBBH',b'SDVT',tw,th,w,h,0,1,0)+payload+mask
