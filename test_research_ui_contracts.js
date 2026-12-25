const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('index.html','utf8');
const slice=(start,end)=>html.slice(html.indexOf(start),html.indexOf(end,html.indexOf(start)));
const nodes={};const node=id=>nodes[id]??=( {value:'',innerHTML:'',textContent:''});
const ctx=vm.createContext({console,Promise,AbortController,$:node,
 toEnglishTerms:t=>({...t,country:t.countryEN||t.country}),normLite:s=>String(s).toLowerCase(),
 currentResearchToken:0, money:x=>String(x),esc:String});
vm.runInContext(slice('function researchIdentityDecision(','async function resolveCoinViaBackend('),ctx);
vm.runInContext(slice('function identityReviewHtml(', 'async function buildResearch('),ctx);
const local={country:'Greece',countryEN:'Greece',denom:'5 drachma',year:'1901'};
const decision=(data,t=local)=>ctx.researchIdentityDecision(t,'original issue description',data);
assert.equal(decision(null).ok,true);
assert.equal(decision({status:'unresolved',best:null,candidates:[]}).ok,true);
assert.equal(decision({status:'review',ambiguous:true}).ok,false);
assert.equal(decision({status:'review',best:{country:'Serbia'}}).ok,false);
assert.equal(decision({status:'review',best:{country:'Greece',reasons:['year before currency period']}}).ok,false);
assert.equal(decision({status:'review',negative_flags:['BANKNOTE']}).ok,false);
assert.equal(decision(null,{country:'',denom:'2 euro',year:'2022'}).ok,false);
const resolved=decision({status:'resolved',best:{country:'Greece',year:1901,denomination_value:5,currency:'Greek drachma'}});
assert.equal(resolved.parsed.raw,'original issue description');
// Only the year is missing (illegible date in a coin photo): name the coin and
// ask for the year; never claim the country or currency is unknown.
const noYear={status:'resolved',best:{country:'Greece',denomination_value:2,currency:'euro',year:null}};
assert.equal(decision(noYear,{country:'Greece',denom:'2 euro',year:''}).ok,false);
assert.match(ctx.identityReviewHtml(noYear),/Only the year is missing.*Greece.*2 euro/);
assert.match(ctx.identityReviewHtml({status:'review',best:{country:'Greece',year:null}}),/needs review/);
assert.match(ctx.identityReviewHtml({...noYear,negative_flags:['BANKNOTE']}),/needs review/);
assert.equal(resolved.parsed.countryEN,'Greece');
// Both research screens share this handoff. A subunit remains a subunit
// even if the free-text parser supplied a conflicting main-unit label.
const grd={country:'Greece',currency_code:'GRD',currency:'Greek drachma',year:1912,
 denomination_value:10,denomination_label:'10 lepton'};
const lepta=decision({status:'resolved',best:grd},{...local,denom:'10 drachma'});
assert.equal(lepta.parsed.denom,'10 lepton');
assert.equal(ctx.resolvedFaceLabel(grd),'10 lepton');
assert.equal(ctx.resolvedFaceLabel(resolved.resolution.best),'5 Greek drachma');
const half={...grd,year:1834,denomination_value:0.5,denomination_label:null};
assert.equal(decision({status:'resolved',best:half},{...local,denom:'2 drachma'}).parsed.denom,'0.5 Greek drachma');
for (const reason of [{year_note:'year_range'},{year_note:'multiple_years'},{multiple_denominations:true}]){
 assert.equal(decision({status:'review',best:{...grd,...reason}}).ok,false);
 assert.match(ctx.identityReviewHtml({best:reason}),reason.year_note?/single year/:/one coin denomination/);
}
assert.equal(ctx.marketAvailabilityMessage({provider_statuses:{'MA-Shops':'error'}}).title,'Market source unavailable.');
assert.equal(ctx.marketAvailabilityMessage({provider_statuses:{'MA-Shops':'ok'},offers:[]}),null);

(async()=>{
 // Execute the actual orchestration with a stalled price request. Catalogue
 // work must start and complete without waiting for the marketplace.
 let finishPrice, specDone=false;
 const pricePending=new Promise(resolve=>finishPrice=resolve);
 Object.assign(ctx,{lastPriceResearchSnapshot:{},currentResearchKey:'old',activePriceResearchController:null,
 activeCatalogLookupController:null,currentCatalogToken:0,localStorage:{getItem:()=>null},defaultApiEndpoint:()=>'/api/coin-search',
 baseTerms:()=>local,resolveCoinViaBackend:async()=>({ok:true,parsed:local,searchVariants:[],resolution:null}),
 searchVariants:()=>[],providerLinks:()=>[],renderOffers:()=>{},renderOwnedBox:()=>{},checkOwnCollection:()=>[],
 autoResearch:()=>pricePending,fetchCatalogLookup:async()=>{specDone=true}});
 node('rFreeText').value='Greece 5 drachma 1901';node('mWeight').value='999';
 vm.runInContext(slice('async function buildResearch(){',"$('researchBtn').onclick"),ctx);
 const run=ctx.buildResearch();
 await new Promise(resolve=>setImmediate(resolve));
 assert.equal(specDone,true);assert.equal(node('mWeight').value,'');
 finishPrice();await run;

 // Delayed spot results must not write the previous coin's melt value.
 let finishSpot;
 Object.assign(ctx,{fetchMetalSpotFromBackend:()=>new Promise(resolve=>finishSpot=resolve),
 refreshFineMetalGrams:()=>3.5});
 node('mMetal').value='silver';node('mWeight').value='7';node('mFineness').value='500';
 const start=html.indexOf('async function calculateMainMetalValueAuto(){');
 const end=html.indexOf('\n}',start)+2;
 vm.runInContext(html.slice(start,end),ctx);
 const melt=ctx.calculateMainMetalValueAuto();
 ctx.currentResearchToken++;node('mValue').value='new coin pending';
 finishSpot({silver:30,eur:0.9});await melt;
 assert.equal(node('mValue').value,'new coin pending');
 vm.runInContext(slice('function metalFineness(', 'function parseNumistaComposition('),ctx);
 Object.assign(ctx,{parseNumistaComposition:()=>({precious:true,metal:'silver',label:'Silver',fineness:null}),
 fetchSpotPricesUSD:async()=>({silver:31.1034768}),fetchUsdToEur:async()=>0.9});
 const match={composition:'Silver',weight_g:7,fineness_per_mille:500};
 const intrinsic=await ctx.intrinsicMetalValueEUR(match);
 assert.equal(intrinsic.fineGrams,3.5);
 assert.ok(Math.abs(intrinsic.valueEUR-3.15)<1e-10);
 await ctx.populateMetalIntelligence('auction',match);
 assert.equal(node('auctionFine').value,'3.500');
 assert.equal(node('auctionFineness').value,'500');
 assert.equal(ctx.metalFineness({fineness_per_mille:1001},{fineness:500}),0);
 assert.equal(ctx.metalFineness({}, {fineness:925}),925);
 vm.runInContext(slice('function parseNumistaComposition(', 'function refreshFineMetalGrams('),ctx);
 const alloy={composition:'Copper-nickel (75% copper, 25% nickel)',weight_g:11};
 assert.equal(ctx.parseNumistaComposition(alloy.composition).fineness,null);
 await ctx.populateMetalIntelligence('auction',alloy);
 assert.equal(node('auctionWeight').value,'11');
 for(const field of ['auctionFineness','auctionFine','auctionMelt'])assert.equal(node(field).value,'—');
 const silver={composition:'Silver (.835)',weight_g:18,fineness_per_mille:835};
 assert.equal(ctx.parseNumistaComposition(silver.composition).fineness,835);
 await ctx.populateMetalIntelligence('auction',silver);
 assert.equal(node('auctionFine').value,'15.030');
 console.log('PASS: shared identity policy, source errors, independent specs, stale metal protection');
})().catch(e=>{console.error(e);process.exitCode=1});
