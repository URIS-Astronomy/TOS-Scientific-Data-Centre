/* All FITS data remains in this worker's virtual filesystem. */
let py,ready;
async function init(){
 if(!ready)ready=(async()=>{importScripts('https://cdn.jsdelivr.net/pyodide/v0.29.2/full/pyodide.js');py=await loadPyodide({indexURL:'https://cdn.jsdelivr.net/pyodide/v0.29.2/full/'});await py.loadPackage('astropy');const r=await fetch('science_engine.py?v=54');if(!r.ok)throw Error('Science engine missing');await py.runPythonAsync(await r.text());return true})();
 return ready;
}
self.onmessage=async e=>{
 const {id,op,args={},buffer,blob}=e.data;
 try{
  if(!py)self.postMessage({id,progress:'Loading local Astropy engine (first use downloads scientific runtime)…'});
  await init();
  if(op==='open'){
   py.runPython('close()');
   try{py.FS.unmount('/tos-files')}catch(e){}
   try{py.FS.mkdir('/tos-files')}catch(e){}
   try{py.FS.unlink('/tos-input.fits')}catch(e){}
   const file=blob||new Blob([buffer]);if(!file.size)throw Error('Empty FITS file');
   if(py.FS.filesystems.WORKERFS){py.FS.mount(py.FS.filesystems.WORKERFS,{blobs:[{name:'input.fits',data:file}]},'/tos-files');args.path='/tos-files/input.fits'}
   else{if(file.size>256*1024*1024)throw Error('This runtime lacks file-backed access; in-memory fallback limit 256 MiB.');py.FS.writeFile('/tos-input.fits',new Uint8Array(await file.arrayBuffer()));args.path='/tos-input.fits'}
   args.max_pixels=Number(args.max_pixels)||16000000;
  }
  py.globals.set('_tos_op',op);py.globals.set('_tos_args',JSON.stringify(args));
  const result=py.runPython('dispatch(_tos_op, json.loads(_tos_args))');
  self.postMessage({id,result:JSON.parse(result)});
 }catch(e){self.postMessage({id,error:String(e.message||e).slice(-1400)})}
};