// Self-contained worker. Estimate a separate noise floor in each frequency band.
function reduceRoomNoise({samples,rate,depth},progress){
 const n=samples.length,N=2048,H=N/4,K=N/2+1,frames=Math.ceil(n/H)+3
 const win=new Float64Array(N),re=win.slice(),im=win.slice(),cos=win.slice(),sin=win.slice(),rev=new Uint16Array(N)
 for(let i=0;i<N;i++){
  win[i]=.5-.5*Math.cos(2*Math.PI*i/N)
  cos[i]=Math.cos(2*Math.PI*i/N);sin[i]=Math.sin(2*Math.PI*i/N)
  rev[i]=(rev[i>>1]>>1)|((i&1)*(N>>1))
 }
 function fft(direction){
  for(let i=0;i<N;i++){let j=rev[i];if(j>i){let a=re[i],b=im[i];re[i]=re[j];im[i]=im[j];re[j]=a;im[j]=b}}
  for(let half=1;half<N;half*=2)for(let p=0;p<N;p+=2*half){
   for(let j=p,w=0;j<p+half;j++,w+=N/(half*2)){
    const k=j+half,c=cos[w],s=direction*sin[w],a=c*re[k]-s*im[k],b=c*im[k]+s*re[k]
    re[k]=re[j]-a;im[k]=im[j]-b;re[j]+=a;im[j]+=b
   }
  }
 }
 const indices=[],out=new Float32Array(n)
 let peak=0
 for(let i=0;i+N<=n;i+=H){
  let p=0;for(let j=i;j<i+N;j+=4)p+=samples[j]*samples[j]
  peak=Math.max(p,peak);if(p>1e-10)indices.push({i,p})
 }
 if(indices.length<4)throw Error('Use uma gravação com pelo menos 0,1 segundo de som.')
 indices.sort((a,b)=>a.p-b.p)
 const count=Math.min(350,Math.max(3,Math.ceil(indices.length*.18))),floor=new Float64Array(K)
 function forward(offset){
  im.fill(0);for(let i=0;i<N;i++)re[i]=(samples[offset+i]||0)*win[i]
  fft(-1)
 }
 for(let j=0;j<count;j++){
  forward(indices[Math.floor(j*Math.max(count,indices.length*.18)/count)].i)
  for(let k=0;k<K;k++)floor[k]+=(re[k]**2+im[k]**2)/count
 }
 const noPause=indices[count-1].p>peak*.09,raw=floor.slice()
 for(let k=0;k<K;k++){
  const neighborhood=raw.slice(Math.max(0,k-10),k+11).sort()
  const median=neighborhood[neighborhood.length>>1]
  if(noPause)floor[k]=Math.min(raw[k],1.7*median)
  else if(k>6)floor[k]=Math.min(raw[k],Math.max(7*median,raw[k]*.45))
 }
 const smoothed=new Float64Array(K).fill(1),gain=smoothed.slice(),min=10**(-depth/20)
 const over=1.1+depth*.045
 for(let f=0;f<frames;f++){
  if(!(f%35))progress(Math.round(f/frames*100))
  const offset=(f-3)*H;forward(offset)
  for(let k=0;k<K;k++){
   const power=re[k]**2+im[k]**2,noise=floor[k]+1e-16
   let target=Math.max(min,1-over*noise/(power+noise*.1))
   if(power>noise*12)target=Math.max(target,.97)
   if(k*rate/N<50)target*=Math.max(min,(k*rate/N/50)**2)
   smoothed[k]+=(target-smoothed[k])*(target>smoothed[k]?.87:.32)
  }
  for(let k=0;k<K;k++)gain[k]=.6*smoothed[k]+.2*(smoothed[k-1]??smoothed[k])+.2*(smoothed[k+1]??smoothed[k])
  for(let k=0;k<N;k++){let g=gain[Math.min(k,N-k)];re[k]*=g;im[k]*=g}
  fft(1)
  for(let j=Math.max(0,-offset);j<Math.min(N,n-offset);j++)out[offset+j]+=re[j]*win[j]/(1.5*N)
 }
 let max=0;for(let i=0;i<n;i++)max=Math.max(max,Math.abs(out[i]))
 if(max>.995)for(let i=0;i<n;i++)out[i]*=.995/max
 return {main:out,noPause}
}
