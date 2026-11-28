import {createContext,ReactNode,useContext} from 'react'
import {useQuery} from '@tanstack/react-query'
import {Navigate,useLocation} from 'react-router-dom'
import {api} from './api'
import {Loading,Shell} from './components'
import type {User} from './types'

const AuthContext=createContext<User|null>(null)
// eslint-disable-next-line react-refresh/only-export-components
export function useUser(){const user=useContext(AuthContext);if(!user)throw new Error('Authentication context missing');return user}
export function Protected({children,admin=false}:{children:ReactNode;admin?:boolean}){const location=useLocation();const query=useQuery({queryKey:['me'],queryFn:()=>api.get<User>('/auth/me').then(r=>r.data),retry:false});if(query.isLoading)return <Loading/>;if(!query.data)return <Navigate to="/login" state={{from:location.pathname}} replace/>;if(admin&&query.data.role!=='admin')return <Navigate to="/dashboard" replace/>;return <AuthContext.Provider value={query.data}><Shell user={query.data}>{children}</Shell></AuthContext.Provider>}

