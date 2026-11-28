export type User={id:number;email:string;role:'user'|'admin'}
export type Milestone={id:number;name:string;target_level:number;reward_coins:number}
export type Offer={id:number;title:string;description:string;category:string;image_url:string|null;is_active:boolean;milestones:Milestone[]}
export type UserOffer={id:number;tracking_id:string;status:string;started_at:string;offer:Offer;earned_milestone_ids:number[];earned_coins:number}
export type Transaction={id:number;amount:number;created_at:string;milestone:string;offer:string;status:string}

