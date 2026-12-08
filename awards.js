(function(root){
'use strict';
const round = x => Math.round((x+Number.EPSILON)*100)/100;
function analyze(d){
 if (!d || !Array.isArray(d.teams) || !Array.isArray(d.weeks) || d.teams.length<2 || !d.weeks.length) throw Error('Expected teams and at least one completed week.');
 const stats = new Map(d.teams.map(t=>[t.id,{id:t.id,name:String(t.name),scores:[],against:[],actual:0,expected:0,wins:0,losses:0,ties:0,lowWins:0,highLosses:0,closeWins:0,topWeeks:0,winStreak:0,lossStreak:0,wrun:0,lrun:0}]));
 if(stats.size!==d.teams.length) throw Error('Duplicate team IDs.');
 let plays=[], weeks=[...d.weeks].sort((a,b)=>a.week-b.week);
 if(weeks.some((w,i)=>!Number.isInteger(w.week)||w.week<1||(i&&w.week!==weeks[i-1].week+1))) throw Error('Weeks must be consecutive positive integers.');
 for(const w of weeks){
  const rows=[]; const seen=new Set();
  if(!Array.isArray(w.games)) throw Error('Missing games in week '+w.week);
  for(const g of w.games){
   if(!stats.has(g.home)||!stats.has(g.away)||g.home===g.away||seen.has(g.home)||seen.has(g.away)||!Number.isFinite(g.homeScore)||!Number.isFinite(g.awayScore)) throw Error('Invalid or duplicate matchup in week '+w.week);
   seen.add(g.home);seen.add(g.away);
   rows.push({id:g.home,opp:g.away,score:g.homeScore,oppScore:g.awayScore},{id:g.away,opp:g.home,score:g.awayScore,oppScore:g.homeScore});
  }
  if(seen.size!==stats.size) throw Error('Every team needs exactly one matchup in week '+w.week);
  const sorted=rows.map(r=>r.score).sort((a,b)=>a-b), n=sorted.length;
  const median=(sorted[Math.floor((n-1)/2)]+sorted[Math.floor(n/2)])/2;
  for(const r of rows){
   const s=stats.get(r.id), margin=round(r.score-r.oppScore), win=margin>0, loss=margin<0;
   s.scores.push(r.score);s.against.push(r.oppScore);
   s.actual+=win?1:loss?0:.5;
   s.expected+=rows.filter(q=>q.id!==r.id).reduce((a,q)=>a+(r.score>q.score?1:r.score===q.score?.5:0),0)/(n-1);
   if(win){s.wins++;s.wrun++;s.lrun=0;if(r.score<median)s.lowWins++;if(margin<5)s.closeWins++;}
   else if(loss){s.losses++;s.lrun++;s.wrun=0;if(r.score>median)s.highLosses++;}
   else {s.ties++;s.wrun=0;s.lrun=0;}
   s.winStreak=Math.max(s.winStreak,s.wrun);s.lossStreak=Math.max(s.lossStreak,s.lrun);if(r.score===sorted[n-1])s.topWeeks++;
   plays.push({...r,name:s.name,oppName:stats.get(r.opp).name,week:w.week,margin});
  }
 }
 const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
 const all=[...stats.values()].map(s=>({...s,pf:round(mean(s.scores)*s.scores.length),pa:round(mean(s.against)*s.against.length),avgPA:round(mean(s.against)),sd:Math.sqrt(mean(s.scores.map(x=>(x-mean(s.scores))**2))),luck:s.actual-s.expected,improvement:s.scores.length>=2?mean(s.scores.slice(-Math.floor(s.scores.length/2)))-mean(s.scores.slice(0,Math.floor(s.scores.length/2))):null}));
 const awards=[];
 function add(title,desc,icon,rows,key,unit,ascending=false,eligible=()=>true){
  const ranked=rows.filter(r=>eligible(r)&&Number.isFinite(r[key])).sort((a,b)=>(ascending?1:-1)*(a[key]-b[key]));
  if(!ranked.length)return;
  const top=ranked[0][key], tied=ranked.filter(r=>Math.abs(r[key]-top)<1e-8);
  awards.push({title,desc,icon,value:round(top),unit,winners:tied.map(r=>r.name+(r.week?' · Week '+r.week:'')),runner:ranked.find(r=>Math.abs(r[key]-top)>=1e-8)?.name||null});
 }
 add('The Juggernaut','Most total points scored','🔥',all,'pf','pts');
 add('The Poverty Franchise','Fewest total points scored','🪙',all,'pf','pts',true);
 add('The Fraud','Most actual wins above expected wins','🎭',all,'luck','wins',false,r=>r.luck>0);
 add('The Cursed','Most actual wins below expected wins','💀',all,'luck','wins',true,r=>r.luck<0);
 add('Mickey Mouse Schedule','Lowest average opponent score','🐭',all,'avgPA','pts/wk',true);
 add('Trial by Fire','Highest average opponent score','⚔️',all,'avgPA','pts/wk');
 add('Nuclear Explosion','Highest single-week score','💥',plays,'score','pts');
 add('The Disasterclass','Lowest single-week score','🧨',plays,'score','pts',true);
 if(weeks.length>=2){add('Mr. Consistent','Lowest weekly scoring standard deviation','🎯',all,'sd','pts',true);add('The Roller Coaster','Highest weekly scoring standard deviation','🎢',all,'sd','pts');add('The Comeback Kid','Largest improvement: last vs first equal-length half','📈',all,'improvement','pts/wk',false,r=>r.improvement>0);}
 add('The Dynasty','Longest winning streak','👑',all,'winStreak','weeks',false,r=>r.winStreak>0);
 add('The Titanic','Longest losing streak','🚢',all,'lossStreak','weeks',false,r=>r.lossStreak>0);
 add('No Mercy','Largest margin of victory','⚡',plays,'margin','pts',false,r=>r.margin>0);
 add('Heartbreak Award','Smallest margin of defeat','💔',plays.map(r=>({...r,defeat:-r.margin})),'defeat','pts',true,r=>r.defeat>0);
 add('The Escape Artist','Most wins below weekly league median','🪄',all,'lowWins','wins',false,r=>r.lowWins>0);
 add('The Robbery Victim','Most losses above weekly league median','🚨',all,'highLosses','losses',false,r=>r.highLosses>0);
 add('Plot Armor','Most wins by less than five points','🛡️',all,'closeWins','wins',false,r=>r.closeWins>0);
 add('The Final Boss','Most weeks tied for highest scorer','👹',all,'topWeeks','weeks',false,r=>r.topWeeks>0);
 return {awards,teams:all.sort((a,b)=>b.pf-a.pf),weeks:weeks.length};
}
const demo={name:'Demo League',year:2026,teams:['Team A','Team B','Team C','Team D','Team E','Team F'].map((name,id)=>({id,name})),weeks:Array.from({length:8},(_,w)=>({week:w+1,games:Array.from({length:3},(_,i)=>{let order=[0,1,2,3,4,5];for(let j=0;j<w;j++)order.splice(1,0,order.pop());const home=order[i],away=order[5-i];return {home,away,homeScore:round(72+((w*37+home*29+17)%91)+home*.17),awayScore:round(72+((w*37+away*29+17)%91)+away*.17)};})}))};
const api={analyze,demo}; if(typeof module!=='undefined')module.exports=api; else root.FantasyAwards=api;
})(typeof window!=='undefined'?window:globalThis);
