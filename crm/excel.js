// Import/export in an ephemeral worker. The workbook is never sent to the CDN.
async function transform(input){
 const r=await fetch('https://cdn.jsdelivr.net/npm/exceljs@4.4.0/dist/exceljs.min.js',{credentials:'omit',referrerPolicy:'no-referrer',integrity:'sha256-fknaaFiOJQ27i7oZDSyqirN4fMAoS9odiy+AXE33Qsk=',signal:AbortSignal.timeout(20000)})
 if(!r.ok)throw Error('Não foi possível carregar o leitor de Excel.')
 const url=URL.createObjectURL(new Blob([await r.arrayBuffer(),'\n;('+worker.toString()+')()'],{type:'text/javascript'}))
 let w,timer
 try{
  w=new Worker(url)
  return await new Promise((resolve,reject)=>{
   timer=setTimeout(()=>reject(Error('A planilha excedeu o tempo de processamento.')),20000)
   w.onerror=()=>reject(Error('Não foi possível iniciar o Excel.'))
   w.onmessage=e=>e.data.error?reject(Error(e.data.error)):resolve(e.data.value)
   w.postMessage(input)
  })
 }finally{clearTimeout(timer);w?.terminate();URL.revokeObjectURL(url)}
}
function worker(){
 self.onmessage=async({data})=>{
  try{
   const book=new self.ExcelJS.Workbook()
   if(data.rows){
    const sheet=book.addWorksheet('Jarvis',{views:[{state:'frozen',ySplit:1}]})
    sheet.addRows(data.rows.map(r=>r.map(x=>typeof x==='number'?x:String(x??''))))
    sheet.columns.forEach((col,i)=>col.width=i===0?38:30)
    sheet.getRow(1).eachCell(cell=>{cell.font={bold:true,color:{argb:'FFFFFFFF'}};cell.fill={type:'pattern',pattern:'solid',fgColor:{argb:'FF126957'}}})
    self.postMessage({value:await book.xlsx.writeBuffer()});return
   }
   const b=new DataView(data.bytes)
   let end=b.byteLength-22
   while(end>=0&&b.getUint32(end,true)!==0x06054b50)end--
   if(end<0)throw Error('Arquivo XLSX inválido.')
   let i=b.getUint32(end+16,true),sum=0
   while(i<end){
    if(b.getUint32(i,true)!==0x02014b50)throw Error('Formato não suportado.')
    sum+=b.getUint32(i+24,true)
    if(sum>8000000)throw Error('Reduza a planilha para o modelo de 50 contatos.')
    i+=46+b.getUint16(i+28,true)+b.getUint16(i+30,true)+b.getUint16(i+32,true)
   }
   await book.xlsx.load(data.bytes)
   const sheet=book.worksheets[0]
   if(book.worksheets.length!==1||!sheet||sheet.rowCount>51||sheet.columnCount>4)throw Error('Use uma única aba com quatro colunas e até 50 contatos.')
   const out=[]
   sheet.eachRow(row=>{
    if(row.hidden)throw Error('Reveja as linhas ocultas antes de importar.')
    out.push([1,2,3,4].map(n=>{
     const c=row.getCell(n)
     if(c.formula||c.value?.formula||c.value?.sharedFormula)throw Error('Cole somente valores, sem fórmulas.')
     return String(c.text||'')
    }))
   })
   self.postMessage({value:out})
  }catch(e){self.postMessage({error:e.message||'Planilha inválida'})}
 }
}
export async function workbook(file){
 if(file.size>1000000)throw Error('A planilha deve ter no máximo 1 MB.')
 const rows=await transform({bytes:await file.arrayBuffer()})
 return rows.map(row=>row.map(x=>'"'+x.replaceAll('"','""')+'"').join(';')).join('\n')
}
export async function exportBook(name,rows){
 const blob=new Blob([await transform({rows})],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'})
 const url=URL.createObjectURL(blob),a=document.createElement('a')
 a.href=url;a.download=name+'.xlsx';a.click();setTimeout(()=>URL.revokeObjectURL(url),10000)
}
