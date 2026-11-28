import {BrowserRouter,Route,Routes} from 'react-router-dom'
import {Protected} from './auth'
import {Admin,AuthPage,Dashboard,Explore,Landing,MyOffers,OfferDetail,Wallet} from './pages'

export default function App(){return <BrowserRouter><Routes><Route path="/" element={<Landing/>}/><Route path="/login" element={<AuthPage mode="login"/>}/><Route path="/register" element={<AuthPage mode="register"/>}/><Route path="/dashboard" element={<Protected><Dashboard/></Protected>}/><Route path="/offers" element={<Protected><Explore/></Protected>}/><Route path="/offers/:id" element={<Protected><OfferDetail/></Protected>}/><Route path="/my-offers" element={<Protected><MyOffers/></Protected>}/><Route path="/wallet" element={<Protected><Wallet/></Protected>}/><Route path="/admin" element={<Protected admin><Admin/></Protected>}/></Routes></BrowserRouter>}

