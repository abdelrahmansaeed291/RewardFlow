import {fireEvent,render,screen,waitFor} from '@testing-library/react'
import type {ReactNode} from 'react'
import {QueryClient,QueryClientProvider} from '@tanstack/react-query'
import {MemoryRouter,Route,Routes} from 'react-router-dom'
import {beforeEach,vi} from 'vitest'
import {api} from './api'
import {AuthPage,Explore,OfferDetail,Wallet} from './pages'
import {ChallengePage} from './challenge'

vi.mock('./api',()=>({api:{get:vi.fn(),post:vi.fn()},message:()=> 'Invalid email or password'}))
const get=vi.mocked(api.get)
const post=vi.mocked(api.post)
const offer={id:1,title:'Puzzle Adventure',description:'Solve enchanted puzzles',category:'Puzzle',image_url:null,is_active:true,milestones:[{id:1,name:'level_1',target_level:1,reward_coins:50}]}

function wrapper(ui:ReactNode,path='/'){
  const client=new QueryClient({defaultOptions:{queries:{retry:false},mutations:{retry:false}}})
  return render(<QueryClientProvider client={client}><MemoryRouter initialEntries={[path]}>{ui}</MemoryRouter></QueryClientProvider>)
}

beforeEach(()=>{get.mockReset();post.mockReset()})

test('shows authentication errors',async()=>{
  post.mockRejectedValue(new Error('denied'))
  wrapper(<AuthPage mode="login"/>)
  fireEvent.change(screen.getByLabelText('Email'),{target:{value:'user@example.com'}})
  fireEvent.change(screen.getByLabelText('Password'),{target:{value:'bad-password'}})
  fireEvent.click(screen.getByRole('button',{name:'Log in'}))
  expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password')
})

test('displays wallet balance and history',async()=>{
  get.mockImplementation((url)=>Promise.resolve({data:url==='/wallet'?{balance:250}:{items:[{id:1,amount:50,created_at:'2026-11-28T12:00:00Z',milestone:'level_1',offer:'Puzzle Adventure',status:'credited'}]}}))
  wrapper(<Wallet/>)
  expect(await screen.findByText((250).toLocaleString())).toBeInTheDocument()
  expect(screen.getByText('+50')).toBeInTheDocument()
})

test('shows an API failure state for offer listing',async()=>{
  get.mockRejectedValue(new Error('offline'))
  wrapper(<Explore/>)
  expect(await screen.findByText('Unable to load this view.')).toBeInTheDocument()
})

test('starts an offer through the API',async()=>{
  get.mockResolvedValue({data:offer})
  post.mockResolvedValue({data:{}})
  wrapper(<Routes><Route path="/offers/:id" element={<OfferDetail/>}/><Route path="/my-offers" element={<p>Started</p>}/></Routes>,'/offers/1')
  fireEvent.click(await screen.findByRole('button',{name:'Start offer'}))
  await waitFor(()=>expect(post).toHaveBeenCalledWith('/offers/1/start'))
  expect(await screen.findByText('Started')).toBeInTheDocument()
})

test('submits an interactive challenge answer',async()=>{
  get.mockResolvedValue({data:{participation_id:7,offer_title:'Puzzle Adventure',earned_coins:0,total_coins:500,completed:false,stages:[{milestone_id:1,name:'level_1',reward_coins:50,prompt:'Which number comes next?',options:['20','24','32','34'],earned:false,unlocked:true,attempts:0}]}})
  post.mockResolvedValue({data:{correct:true,status:'queued',message:'Correct! 50 coins are being verified.',event_id:'challenge_7_1',reward_coins:50}})
  wrapper(<Routes><Route path="/my-offers/:id/challenge" element={<ChallengePage/>}/></Routes>,'/my-offers/7/challenge')
  fireEvent.click(await screen.findByRole('button',{name:/32/}))
  fireEvent.click(screen.getByRole('button',{name:'Submit answer'}))
  await waitFor(()=>expect(post).toHaveBeenCalledWith('/users/me/offers/7/challenge/1/submit',{selected_option:2}))
  expect(await screen.findByText(/Correct! 50 coins/)).toBeInTheDocument()
})
