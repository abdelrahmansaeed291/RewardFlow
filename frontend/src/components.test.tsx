import {render,screen} from '@testing-library/react'
import {MemoryRouter} from 'react-router-dom'
import {OfferCard} from './components'

test('renders an offer with reward and milestones',()=>{render(<MemoryRouter><OfferCard offer={{id:1,title:'Puzzle Adventure',description:'Solve puzzles',category:'Puzzle',image_url:null,is_active:true,milestones:[{id:1,name:'level_1',target_level:1,reward_coins:50}]}}/></MemoryRouter>);expect(screen.getByText('Puzzle Adventure')).toBeInTheDocument();expect(screen.getByText((50).toLocaleString())).toBeInTheDocument();expect(screen.getByText('1 milestones')).toBeInTheDocument()})

