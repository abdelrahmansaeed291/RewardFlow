import {useMutation,useQuery,useQueryClient} from '@tanstack/react-query'
import {Coins,Play} from 'lucide-react'
import {Link,useNavigate,useParams} from 'react-router-dom'

import {api,message} from './api'
import {Empty,ErrorState,Loading,PageTitle} from './components'
import type {Offer,UserOffer} from './types'

export function OfferDetail(){
  const {id}=useParams()
  const navigate=useNavigate()
  const queryClient=useQueryClient()
  const offer=useQuery({queryKey:['offer',id],queryFn:()=>api.get<Offer>(`/offers/${id}`).then(r=>r.data)})
  const start=useMutation({
    mutationFn:()=>api.post<UserOffer>(`/offers/${id}/start`).then(r=>r.data),
    onSuccess:participation=>{
      queryClient.invalidateQueries({queryKey:['my-offers']})
      navigate(`/my-offers/${participation.id}/challenge`)
    },
  })
  if(offer.isLoading)return <Loading/>
  if(!offer.data)return <ErrorState text="Offer not found."/>
  const total=offer.data.milestones.reduce((sum,milestone)=>sum+milestone.reward_coins,0)
  return <>
    <Link to="/offers" className="text-violet-300">Back to offers</Link>
    <div className="mt-5 grid gap-8 lg:grid-cols-[1.2fr_.8fr]">
      <section>
        <span className="badge">{offer.data.category}</span>
        <h1 className="mt-4 text-4xl font-bold sm:text-5xl">{offer.data.title}</h1>
        <p className="mt-5 max-w-2xl text-lg leading-relaxed text-slate-400">{offer.data.description}</p>
        <div className="card mt-8 p-6"><h2 className="text-xl font-bold">How to earn</h2><p className="mt-2 text-slate-400">Start the offer, solve each interactive question, and unlock milestones in order. Correct answers travel through the real reward worker before coins reach your wallet.</p></div>
      </section>
      <aside className="card p-6">
        <div className="flex items-center justify-between"><h2 className="text-2xl font-bold">Challenge path</h2><span className="flex items-center gap-1 font-bold text-amber-300"><Coins size={18}/>{total}</span></div>
        <div className="my-6 space-y-3">{offer.data.milestones.map((milestone,index)=><div className="flex items-center gap-4 rounded-xl bg-white/5 p-4" key={milestone.id}><span className="grid h-9 w-9 place-items-center rounded-full bg-violet-500/20 font-bold text-violet-300">{index+1}</span><div className="flex-1"><p className="font-semibold capitalize">{milestone.name.replaceAll('_',' ')}</p><p className="text-sm text-slate-500">Solve question {index+1}</p></div><span className="font-semibold text-amber-300">+{milestone.reward_coins}</span></div>)}</div>
        {start.isError&&<p className="mb-3 text-rose-300">{message(start.error)}</p>}
        <button onClick={()=>start.mutate()} disabled={start.isPending} className="btn-primary w-full"><Play size={18}/>{start.isPending?'Starting…':'Start and play'}</button>
      </aside>
    </div>
  </>
}

export function MyOffers(){
  const mine=useQuery({queryKey:['my-offers'],queryFn:()=>api.get<UserOffer[]>('/users/me/offers').then(r=>r.data)})
  if(mine.isLoading)return <Loading/>
  if(mine.isError)return <ErrorState/>
  return <>
    <PageTitle eyebrow="Progress" title="My offers" copy="Solve challenges, unlock milestones, and watch the worker credit your wallet."/>
    {!mine.data?.length?<Empty title="No active offers yet" copy="Explore the catalog and start a challenge to see progress here."/>:<div className="space-y-4">{mine.data.map(item=>{
      const progress=Math.round(item.earned_milestone_ids.length/item.offer.milestones.length*100)
      return <article key={item.id} className="card p-5 sm:p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row"><div><span className="badge">{item.status}</span><h2 className="mt-3 text-2xl font-bold">{item.offer.title}</h2><p className="mt-1 text-sm text-slate-500">Interactive questions · {item.offer.milestones.length} milestones</p></div><div className="sm:text-right"><p className="text-sm text-slate-400">Earned</p><p className="text-2xl font-bold text-amber-300">{item.earned_coins} coins</p></div></div>
        <div className="mt-5 h-2 overflow-hidden rounded-full bg-white/10"><div className="h-full rounded-full bg-gradient-to-r from-violet-500 to-cyan-400 transition-all" style={{width:`${progress}%`}}/></div>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3"><p className="text-sm text-slate-400">{item.earned_milestone_ids.length} of {item.offer.milestones.length} verified</p><Link to={`/my-offers/${item.id}/challenge`} className={item.status==='completed'?'btn-ghost':'btn-primary'}><Play size={18}/>{item.status==='completed'?'Review challenge':'Play challenge'}</Link></div>
      </article>
    })}</div>}
  </>
}
