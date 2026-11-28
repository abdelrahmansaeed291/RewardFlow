import {render,screen} from '@testing-library/react'
import {MemoryRouter} from 'react-router-dom'
import {Logo,OfferCard} from './components'
import type {Offer,UserOffer} from './types'

const offer:Offer={id:1,title:'Puzzle Adventure',description:'Solve puzzles',category:'Puzzle',image_url:null,is_active:true,milestones:[{id:1,name:'level_1',target_level:1,reward_coins:50},{id:2,name:'level_5',target_level:5,reward_coins:150}]}

function participation(earned:number[],status='active'):UserOffer{return {id:7,tracking_id:'trk_test',status,started_at:'2026-11-28T12:00:00Z',offer,earned_milestone_ids:earned,earned_coins:earned.length===2?200:earned.length===1?50:0}}

test('supports an authenticated logo destination',()=>{
  render(<MemoryRouter><Logo to="/offers"/></MemoryRouter>)
  expect(screen.getByRole('link',{name:'Reward Flow'})).toHaveAttribute('href','/offers')
})

test('shows View offer before a challenge is started',()=>{
  render(<MemoryRouter><OfferCard offer={offer}/></MemoryRouter>)
  expect(screen.getByText('Puzzle Adventure')).toBeInTheDocument()
  expect(screen.getByRole('link',{name:'View offer'})).toHaveAttribute('href','/offers/1')
  expect(screen.getByText('2 milestones')).toBeInTheDocument()
})

test('shows progress and Continue for an active challenge',()=>{
  render(<MemoryRouter><OfferCard offer={offer} participation={participation([1])}/></MemoryRouter>)
  expect(screen.getByText('In progress')).toBeInTheDocument()
  expect(screen.getByText('1 of 2')).toBeInTheDocument()
  expect(screen.getByText('50% complete')).toBeInTheDocument()
  expect(screen.getByRole('progressbar',{name:'Puzzle Adventure progress'})).toHaveAttribute('aria-valuenow','50')
  expect(screen.getByRole('link',{name:'Continue'})).toHaveAttribute('href','/my-offers/7/challenge')
})

test('shows Completed when every milestone is earned',()=>{
  render(<MemoryRouter><OfferCard offer={offer} participation={participation([1,2],'completed')}/></MemoryRouter>)
  expect(screen.getByText('2 of 2')).toBeInTheDocument()
  expect(screen.getByText('100% complete')).toBeInTheDocument()
  expect(screen.getByRole('link',{name:'Completed'})).toHaveAttribute('href','/my-offers/7/challenge')
})

