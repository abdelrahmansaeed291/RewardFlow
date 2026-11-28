export type User={id:number;email:string;role:'user'|'admin'}
export type Milestone={id:number;name:string;target_level:number;reward_coins:number}
export type Offer={id:number;title:string;description:string;category:string;image_url:string|null;is_active:boolean;milestones:Milestone[]}
export type UserOffer={id:number;tracking_id:string;status:string;started_at:string;offer:Offer;earned_milestone_ids:number[];earned_coins:number}
export type Transaction={id:number;amount:number;created_at:string;milestone:string;offer:string;status:string}
export type ChallengeStage={milestone_id:number;name:string;reward_coins:number;prompt:string|null;options:string[];earned:boolean;unlocked:boolean;attempts:number}
export type Challenge={participation_id:number;offer_title:string;earned_coins:number;total_coins:number;completed:boolean;stages:ChallengeStage[]}
export type ChallengeResult={correct:boolean;status:string;message:string;event_id?:string;reward_coins:number}

