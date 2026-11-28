import {useEffect,useState} from 'react'
import {useMutation,useQuery,useQueryClient} from '@tanstack/react-query'
import {BrainCircuit,CheckCircle2,Coins,LoaderCircle,LockKeyhole,Sparkles,XCircle} from 'lucide-react'
import {Link,useParams} from 'react-router-dom'

import {api,message} from './api'
import {ErrorState,Loading,PageTitle} from './components'
import type {Challenge,ChallengeResult} from './types'

export function ChallengePage(){
  const {id}=useParams()
  const queryClient=useQueryClient()
  const [selected,setSelected]=useState<number|null>(null)
  const [feedback,setFeedback]=useState<{correct:boolean;text:string}|null>(null)
  const challenge=useQuery({queryKey:['challenge',id],queryFn:()=>api.get<Challenge>(`/users/me/offers/${id}/challenge`).then(r=>r.data),refetchInterval:1500})
  const active=challenge.data?.stages.find(stage=>stage.unlocked)
  useEffect(()=>{setSelected(null);setFeedback(null)},[active?.milestone_id])
  const submit=useMutation({
    mutationFn:({milestoneId,option}:{milestoneId:number;option:number})=>api.post<ChallengeResult>(`/users/me/offers/${id}/challenge/${milestoneId}/submit`,{selected_option:option}).then(r=>r.data),
    onSuccess:data=>{
      setFeedback({correct:data.correct,text:data.message})
      if(data.correct){
        queryClient.invalidateQueries({queryKey:['my-offers']})
        queryClient.invalidateQueries({queryKey:['wallet']})
        queryClient.invalidateQueries({queryKey:['transactions']})
      }
    },
    onError:error=>setFeedback({correct:false,text:message(error)}),
  })
  if(challenge.isLoading)return <Loading/>
  if(challenge.isError||!challenge.data)return <ErrorState text="Unable to load this challenge."/>
  const progress=challenge.data.stages.filter(stage=>stage.earned).length/challenge.data.stages.length*100
  return <>
    <Link to="/my-offers" className="text-violet-300">Back to my offers</Link>
    <div className="mt-5 flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
      <PageTitle eyebrow="Interactive offer" title={challenge.data.offer_title} copy="Answer correctly to send a completion event through RewardFlow's real reward worker."/>
      <div className="card mb-8 min-w-48 p-5 sm:text-right"><p className="text-sm text-slate-400">Challenge earnings</p><p className="mt-1 flex items-center gap-2 text-2xl font-bold text-amber-300 sm:justify-end"><Coins size={22}/>{challenge.data.earned_coins} / {challenge.data.total_coins}</p></div>
    </div>
    <div className="mb-8 h-3 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-label="Challenge progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={progress}><div className="h-full rounded-full bg-gradient-to-r from-violet-500 to-cyan-400 transition-all duration-700" style={{width:`${progress}%`}}/></div>
    {challenge.data.completed&&<div className="card mb-8 border-emerald-400/30 bg-emerald-400/10 p-6 text-center"><Sparkles className="mx-auto text-emerald-300" size={36}/><h2 className="mt-3 text-2xl font-bold">Offer complete!</h2><p className="mt-2 text-emerald-100">Every milestone is verified and {challenge.data.earned_coins} coins are in your wallet.</p><Link to="/wallet" className="btn-primary mt-5">View wallet</Link></div>}
    <div className="space-y-5">{challenge.data.stages.map((stage,index)=>{
      const isActive=stage.unlocked&&!stage.earned
      return <section key={stage.milestone_id} className={`card overflow-hidden ${isActive?'border-violet-400/50':''}`}>
        <div className="flex items-center gap-4 border-b border-white/10 p-5"><span className={`grid h-11 w-11 place-items-center rounded-xl ${stage.earned?'bg-emerald-400/15 text-emerald-300':isActive?'bg-violet-500/20 text-violet-300':'bg-white/5 text-slate-500'}`}>{stage.earned?<CheckCircle2/>:isActive?<BrainCircuit/>:<LockKeyhole/>}</span><div className="flex-1"><p className="text-sm font-semibold uppercase tracking-wider text-slate-500">Milestone {index+1}</p><h2 className="text-xl font-bold capitalize">{stage.name.replaceAll('_',' ')}</h2></div><span className="flex items-center gap-1 font-bold text-amber-300"><Coins size={18}/>+{stage.reward_coins}</span></div>
        {stage.earned&&<div className="p-5 text-emerald-300">Verified and credited to your wallet.</div>}
        {!stage.earned&&!stage.unlocked&&<div className="p-5 text-slate-500">Complete the previous milestone to unlock this challenge.</div>}
        {isActive&&<div className="p-5 sm:p-7">
          <p className="text-lg font-semibold">{stage.prompt}</p>{stage.attempts>0&&<p className="mt-2 text-sm text-slate-500">Attempts: {stage.attempts}</p>}
          <div className="mt-5 grid gap-3 sm:grid-cols-2">{stage.options.map((option,optionIndex)=><button key={option} type="button" aria-pressed={selected===optionIndex} onClick={()=>{setSelected(optionIndex);setFeedback(null)}} className={`min-h-14 rounded-xl border p-4 text-left transition ${selected===optionIndex?'border-violet-400 bg-violet-500/15 text-white':'border-white/10 bg-white/[.03] text-slate-300 hover:border-white/25 hover:bg-white/[.06]'}`}><span className="mr-3 font-bold text-violet-300">{String.fromCharCode(65+optionIndex)}</span>{option}</button>)}</div>
          {feedback&&<div role="status" className={`mt-5 flex items-start gap-3 rounded-xl border p-4 ${feedback.correct?'border-emerald-400/30 bg-emerald-400/10 text-emerald-200':'border-rose-400/30 bg-rose-400/10 text-rose-200'}`}>{feedback.correct?<CheckCircle2 className="shrink-0"/>:<XCircle className="shrink-0"/>}<span>{feedback.text}</span></div>}
          <button className="btn-primary mt-5 w-full sm:w-auto" disabled={selected===null||submit.isPending||Boolean(feedback?.correct)} onClick={()=>selected!==null&&submit.mutate({milestoneId:stage.milestone_id,option:selected})}>{submit.isPending?<><LoaderCircle className="animate-spin" size={18}/>Checking answer…</>:'Submit answer'}</button>
          {feedback?.correct&&<p className="mt-3 text-sm text-slate-400">The worker is verifying your reward. This page refreshes automatically.</p>}
        </div>}
      </section>
    })}</div>
  </>
}
