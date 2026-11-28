import axios from 'axios'

function cookie(name:string){return document.cookie.split('; ').find(v=>v.startsWith(`${name}=`))?.split('=')[1]}
export const api=axios.create({baseURL:'/api',withCredentials:true,headers:{'Content-Type':'application/json'}})
api.interceptors.request.use(config=>{const token=cookie('csrf_cookie');if(token&&config.method&&['post','put','patch','delete'].includes(config.method)){config.headers['X-CSRF-Token']=decodeURIComponent(token)}return config})
export function message(error:unknown){if(axios.isAxiosError(error))return error.response?.data?.error?.message||error.response?.data?.detail||'Something went wrong';return 'Something went wrong'}

