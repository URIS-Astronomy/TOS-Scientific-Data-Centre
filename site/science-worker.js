/* All FITS data remains in this worker's virtual filesystem. */
let py,ready;
async function init(){
 if(!ready)ready=(async()=>{importScripts('https://cdn.jsdelivr.net/pyodide/v0.29.2/full/pyodide.js');py=await loadPyodide({indexURL:'https://cdn.jsdelivr.net/pyodide/v0.29.2/full/'});await py.loadPackage('astropy');const r=await fetch('science_engine.py?v=4');if(!r.ok)throw Error('Science engine missing');await py.runPythonAsync(await r.text());return true})();
 return ready;
}
self.onmessage=async e=>{
 const {id,op,args={},buffer}=e.data;
 try{
  if(!py)self.postMessage({id,progress:'Loading local Astropy engine (first use downloads scientific runtime)…'});
  await init();
  if(op==='open'){
   py.runPython('close()');
   try{py.FS.unlink('/tos-input.fits')}catch(e){}
   if(!buffer||buffer.byteLength>128*1024*1024)throw Error('FITS file limit: 128 MB');
   py.FS.writeFile('/tos-input.fits',new Uint8Array(buffer));
   args.path='/tos-input.fits';
  }
  py.globals.set('_tos_op',op);py.globals.set('_tos_args',JSON.stringify(args));
  const result=py.runPython('dispatch(_tos_op, json.loads(_tos_args))');
  self.postMessage({id,result:JSON.parse(result)});
 }catch(e){self.postMessage({id,error:String(e.message||e).slice(-1400)})}
};