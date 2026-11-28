/* All FITS data remains in this worker's virtual filesystem. */
let py,ready;
async function init(id){const progress=message=>self.postMessage({id,progress:message});
 if(!ready)ready=(async()=>{progress('Runtime 1/3: loading Pyodide…');try{importScripts('https://cdn.jsdelivr.net/pyodide/v0.29.2/full/pyodide.js')}catch(e){throw Error('Runtime script unavailable: '+e.message)}py=await loadPyodide({indexURL:'https://cdn.jsdelivr.net/pyodide/v0.29.2/full/'});progress('Runtime 2/3: loading Astropy and dependencies…');await py.loadPackage('astropy');progress('Runtime 3/3: loading TOS science engine…');const r=await fetch('science_engine.py?v=60');if(!r.ok)throw Error('Science engine missing');await py.runPythonAsync(await r.text());return true})();
 return ready;
}
self.onmessage=async e=>{
 const {id,op,args={},buffer,blob}=e.data;
 try{
  if(!py)self.postMessage({id,progress:'Loading local Astropy engine (first use downloads scientific runtime)…'});
  try{await init(id)}catch(e){throw Error('Science runtime initialization failed: '+e.message+'; reset engine to retry.')}
  if(op==='open'){self.postMessage({id,progress:'Reading original FITS headers and extensions…'});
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