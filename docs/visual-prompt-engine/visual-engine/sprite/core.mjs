export function settings(w,h,cols,rows,count,fps,scale,repeat){
 for(const [v,min,max] of [[w,1,1024],[h,1,1024],[cols,1,32],[rows,1,32],[count,1,128],[fps,1,30],[scale,1,4],[repeat,-1,65535]])if(!Number.isSafeInteger(v)||v<min||v>max)throw Error("Parámetros fuera de rango");
 if(w%cols||h%rows||count>cols*rows)throw Error("Cuadrícula incompatible");
 const cw=w/cols,ch=h/rows,width=cw*scale,height=ch*scale;
 if(width>1024||height>1024||width*height*count>16000000)throw Error("Exportación demasiado grande");
 return {cols,rows,count,fps,scale,repeat,cw,ch,width,height,delay:Math.max(20,Math.round(100/fps)*10)};
}

export function frameRect(s,n){if(!Number.isInteger(n)||n<0||n>=s.count)throw Error("Fotograma inválido");return {x:n%s.cols*s.cw,y:Math.floor(n/s.cols)*s.ch,w:s.cw,h:s.ch}}

export function inspectPNG(bytes){
 if(!(bytes instanceof Uint8Array)||bytes.length<33||bytes.length>16*1024*1024||[137,80,78,71,13,10,26,10].some((v,i)=>bytes[i]!==v))throw Error("PNG inválido");
 const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),w=d.getUint32(16),h=d.getUint32(20);
 if(d.getUint32(8)!==13||String.fromCharCode(...bytes.slice(12,16))!=="IHDR"||w<1||h<1||w>1024||h>1024)throw Error("Cabecera PNG inválida");
 let offset=8,ended=false,hasData=false;
 while(offset+12<=bytes.length){const len=d.getUint32(offset),kind=String.fromCharCode(...bytes.slice(offset+4,offset+8));if(len>bytes.length-offset-12)throw Error("PNG truncado");if(["acTL","fcTL","fdAT"].includes(kind))throw Error("APNG no admitido");if(kind==="IDAT")hasData=true;offset+=len+12;if(kind==="IEND"){if(len!==0)throw Error("IEND inválido");ended=true;break}}
 if(!ended||!hasData||offset!==bytes.length)throw Error("PNG incompleto");return {width:w,height:h};
}

export function encodeFrame(rgba,s,encoder,quantize,applyPalette,first){
 if(!(rgba instanceof Uint8Array||rgba instanceof Uint8ClampedArray)||rgba.length!==s.width*s.height*4)throw Error("RGBA inválido");
 // Flatten against chosen opaque background before encoding. No misleading alpha support.
 const palette=quantize(rgba,256,{format:"rgb565"});
 const index=applyPalette(rgba,palette,"rgb565");
 encoder.writeFrame(index,s.width,s.height,{palette,delay:s.delay,...(first?{repeat:s.repeat}:{})});
}
