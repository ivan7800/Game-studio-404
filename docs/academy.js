"use strict";
const query=document.getElementById("course-query");
const category=document.getElementById("course-category");
const reset=document.getElementById("course-reset");
const count=document.getElementById("course-count");
const empty=document.getElementById("course-empty");
const lessons=Array.from(document.querySelectorAll(".lesson"));
const normalize=s=>s.toLocaleLowerCase("es").normalize("NFD").replace(/\p{M}/gu,"");
function update(){
  const terms=normalize(query.value).trim().split(/\s+/).filter(Boolean);
  let shown=0;
  for(const card of lessons){
    const text=normalize(card.textContent);
    const matches=(category.value==="Todos"||card.dataset.category===category.value)&&terms.every(t=>text.includes(t));
    card.hidden=!matches;
    if(matches)shown++;
  }
  count.textContent=shown+" de "+lessons.length+" cursos";
  empty.hidden=shown!==0;
}
query.addEventListener("input",update);
category.addEventListener("change",update);
reset.addEventListener("click",()=>{query.value="";category.value="Todos";update();query.focus();});
update();
