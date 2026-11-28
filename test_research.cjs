const assert=require('node:assert/strict');
const {separation,fluxRatio,parseFits,csvRows,eventKey,coords,horizontal}=require('./site/research.js');
assert.ok(Math.abs(separation(0,0,1,0)-3600)<1e-8);
assert.ok(Math.abs(separation(359.9,0,0.1,0)-720)<1e-6);
assert.throws(()=>separation(0,91,0,0));
assert.equal(fluxRatio(10,15),100);
assert.deepEqual(csvRows('x,y\n1,2\n3,4\n,5\nbad,3'),[[1,2],[3,4]]);
assert.equal(eventKey({title:'GRB261126A: observation',data:{}}),'GRB 261126A');
function fixture(){
 const b=new ArrayBuffer(5760), a=new Uint8Array(b);a.fill(32,0,2880);
 const cards=['SIMPLE  =                    T','BITPIX  =                   16','NAXIS   =                    2','NAXIS1  =                    2','NAXIS2  =                    2','BSCALE  =                    2','BZERO   =                   10','BLANK   =               -32768','END'];
 for(let j=0;j<cards.length;j++)a.set(Buffer.from(cards[j].padEnd(80,' ')),j*80);
 const v=new DataView(b);[1,2,-32768,4].forEach((x,i)=>v.setInt16(2880+i*2,x));return b;
}
const f=parseFits(fixture());assert.equal(f.w,2);assert.equal(f.h,2);assert.equal(f.pixel(1,0),14);assert.equal(f.pixel(1,1),18);assert.ok(Number.isNaN(f.pixel(0,1)));
assert.throws(()=>parseFits(new ArrayBuffer(100)));
console.log('Research calculations, event grouping and FITS fixture tests passed');

const p=coords({data:{body:'R.A. (J2000) = 01h49m11s\nDec (J2000) = 09d44m38s'}});
assert.ok(Math.abs(p.ra-27.2958333333)<1e-8);
assert.ok(Math.abs(p.dec-9.7438888889)<1e-8);
const z=horizontal(280.46061837,0,0,0,Date.parse('2000-01-01T12:00:00Z'));
assert.ok(Math.abs(z.alt-90)<1e-6);
console.log('Coordinate extraction and sky position tests passed');
