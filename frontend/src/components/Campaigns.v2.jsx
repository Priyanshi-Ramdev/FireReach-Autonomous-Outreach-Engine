import { useEffect,useState } from 'react';
import { Plus, Megaphone, Loader2, CheckCircle2, MapPin, Users, CalendarDays, ArrowUpRight } from 'lucide-react';
import { listCampaigns,createCampaign } from '../api';

export default function Campaigns(){
 const [campaigns,setCampaigns]=useState([]); const [loading,setLoading]=useState(false); const [success,setSuccess]=useState(false);
 const [form,setForm]=useState({name:'',icp:'',count:5,location:''});
 const load=async()=>{try{setCampaigns(await listCampaigns())}catch{}};
 useEffect(()=>{load();const i=setInterval(load,8000);return()=>clearInterval(i)},[]);
 const submit=async(e)=>{e.preventDefault();setLoading(true);setSuccess(false);try{await createCampaign(form.name,form.icp,form.count,form.location);setForm({name:'',icp:'',count:5,location:''});setSuccess(true);await load()}catch(err){alert(err.message)}finally{setLoading(false)}};
 return <div className="page-content"><header className="page-header"><div><div className="eyebrow"><span/>Outreach automation</div><h1>Campaigns</h1><p>Plan, launch, and monitor intelligent prospect sequences.</p></div></header>
  <div className="campaign-layout">
   <section className="panel-card campaign-form-card"><div className="panel-heading"><div><span className="step-number"><Plus size={14}/></span><h2>New campaign</h2></div></div>
    <form onSubmit={submit}>
     <label className="field-label">Campaign name</label><input className="text-field" required value={form.name} onChange={e=>setForm({...form,name:e.target.value})} placeholder="Enterprise expansion — Q1" />
     <label className="field-label">Ideal customer profile</label><textarea className="text-field textarea-field" required rows="4" value={form.icp} onChange={e=>setForm({...form,icp:e.target.value})} placeholder="Industry, company size, technology and buying signals" />
     <div className="form-row"><div><label className="field-label">Target location</label><div className="input-wrap"><MapPin size={16}/><input value={form.location} onChange={e=>setForm({...form,location:e.target.value})} placeholder="Global" /></div></div><div><label className="field-label">Lead target</label><input className="text-field" type="number" min="1" max="20" value={form.count} onChange={e=>setForm({...form,count:e.target.value})}/></div></div>
     {success&&<div className="success-inline"><CheckCircle2 size={16}/> Campaign launched successfully</div>}
     <button className="primary-button wide" disabled={loading}>{loading?<><Loader2 className="spin" size={18}/>Launching campaign</>:<>Launch campaign <ArrowUpRight size={18}/></>}</button>
    </form>
   </section>
   <section className="campaign-history"><div className="section-title-row"><div><h2>Campaign history</h2><p>{campaigns.length} total sequences</p></div></div>
    {campaigns.length===0?<div className="panel-card large-empty"><div className="empty-icon"><Megaphone size={24}/></div><h3>No campaigns yet</h3><p>Create your first sequence to start an automated prospecting flow.</p></div>:<div className="campaign-list">{campaigns.map((camp,i)=><article className="campaign-row" key={camp.id||i}><div className="campaign-icon"><Megaphone size={19}/></div><div className="campaign-copy"><div className="campaign-name-row"><h3>{camp.name}</h3><span className={`status-badge ${camp.status||''}`}>{camp.status||'draft'}</span></div><p>{camp.icp}</p><div className="campaign-meta"><span><Users size={14}/>{camp.target_count} leads</span><span><CalendarDays size={14}/>{camp.created_at?new Date(camp.created_at).toLocaleDateString(): 'Recently'}</span></div></div></article>)}</div>}
   </section>
  </div></div>
}
