export function plan(width,height,cols,rows,count,fps,scale,matte,loop){
 if(![width,height,cols,rows,count,fps,scale].every(Number.isInteger)||width<1||width>1024||height<1||height>1024||cols<1||cols>32||rows<1||rows>32||width%cols||height%rows||count<1||count>Math.min(cols*rows,128)||fps<1||fps>30||![1,2,3,4].includes(scale)||!/^#[0-9a-f]{6}$/i.test(matte)||typeof loop!=="boolean")throw Error("Parámetros de exportación inválidos");
 const cellWidth=width/cols,cellHeight=height/rows,w=cellWidth*scale,h=cellHeight*scale;
 if(w>512||h>512||w*h*count>12000000)throw Error("Límite de exportación: 512 × 512 y 12 millones de píxeles acumulados");
 const frames=Array.from({length:count},(_,i)=>({x:i%cols*cellWidth,y:Math.floor(i/cols)*cellHeight,delay:10*(Math.round((i+1)*100/fps)-Math.round(i*100/fps))}));
 return {width:w,height:h,cellWidth,cellHeight,count,fps,scale,matte,loop,frames};
}

export function readPng(buf){
 if(!(buf instanceof ArrayBuffer)||buf.byteLength<45||buf.byteLength>16*1024*1024)throw Error("PNG requerido, hasta 16 MiB");
 const b=new Uint8Array(buf),v=new DataView(buf);
 if(![137,80,78,71,13,10,26,10].every((x,i)=>b[i]===x)||v.getUint32(8)!==13||String.fromCharCode(...b.slice(12,16))!=="IHDR")throw Error("Cabecera PNG inválida");
 const width=v.getUint32(16),height=v.getUint32(20);if(!width||!height||width>1024||height>1024)throw Error("Máximo 1024 × 1024");
 let offset=8,ended=false,hasData=false;while(offset+12<=b.length){const len=v.getUint32(offset),kind=String.fromCharCode(...b.slice(offset+4,offset+8));if(len>b.length-offset-12)throw Error("PNG truncado");if(["acTL","fcTL","fdAT"].includes(kind))throw Error("APNG no admitido");if(kind==="IDAT")hasData=true;offset+=len+12;if(kind==="IEND"){if(len!==0)throw Error("IEND inválido");ended=true;break}}
 if(!ended||!hasData||offset!==b.length)throw Error("PNG incompleto o datos sobrantes");return {width,height};
}

export function verifyInspection(raw,sha,width,height){
 if(!raw||raw.schema!==1||raw.type!=="404-animation-inspection"||raw.source?.sha256!==sha||raw.source.width!==width||raw.source.height!==height)throw Error("Inspección no corresponde al PNG cargado");
 const p=plan(width,height,raw.cols,raw.rows,raw.analysis?.count,raw.fps,1,"#000000",true);
 return {cols:raw.cols,rows:raw.rows,count:p.count,fps:p.fps};
}
