import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Search, MapPin, Target, Building2, Users, Mail, ArrowRight, Sparkles, Loader2, CheckCircle2, Activity, Zap, ChevronRight } from 'lucide-react';
import { discoverCompanies, discoverLeads, runDirectAgent, getStats, getAnalyticsTrends, getJob, approveJob, listLeads, listCampaigns } from '../api';

export default function Dashboard() {
  const [icp, setIcp] = useState('Series B SaaS startups hiring backend engineers');
  const [location, setLocation] = useState('');
  const [mode, setMode] = useState('guided');
  const [loading, setLoading] = useState('');
  const [error, setError] = useState('');
  const [companies, setCompanies] = useState([]);
  const [leads, setLeads] = useState([]);
  const [selectedCompany, setSelectedCompany] = useState(null);
  const [searched, setSearched] = useState(false);
  const [stats, setStats] = useState({total_leads:0,emails_sent:0,pending_approval:0,active_campaigns:0});
  const [draftModal, setDraftModal] = useState(null);
  const [draftText, setDraftText] = useState('');
  const [draftSending, setDraftSending] = useState(false);
  const [metricModal, setMetricModal] = useState(null);

  useEffect(() => {
    const load = async () => { try { const [s,t] = await Promise.all([getStats(), getAnalyticsTrends()]); setStats(s); } catch {} };
    load(); const interval = setInterval(load, 15000); return () => clearInterval(interval);
  }, []);

  const discover = async (e) => {
    e.preventDefault(); setSearched(true); setLoading(mode === 'autopilot' ? 'Running discovery autopilot...' : 'Mapping ideal companies...'); setError(''); setCompanies([]); setLeads([]); setSelectedCompany(null);
    try {
      if (mode === 'autopilot') { setCompanies(await discoverCompanies(icp, location)); }
      else { setCompanies(await discoverCompanies(icp, location)); }
    } catch (err) { setError(err.message); }
    setLoading('');
  };

  const selectCompany = async (company) => {
    setSelectedCompany(company); setLoading(`Finding decision-makers at ${company.name}...`); setError('');
    try { setLeads(await discoverLeads(icp, company.name, company.domain)); } catch (err) { setError(err.message); }
    setLoading('');
  };

  const generate = async (lead) => {
    if (!lead.email) return;
    setLoading(`Preparing personalized outreach for ${lead.first_name || lead.name || 'the lead'}...`); setError('');
    try {
      const combined = location ? `${icp} in ${location}` : icp;
      const name = lead.first_name ? `${lead.first_name} ${lead.last_name || ''}`.trim() : lead.name || 'Decision Maker';
      const companyName = selectedCompany?.name || lead.company_name || 'Company';
      const started = await runDirectAgent(combined, companyName, lead.email, name, lead.title || 'Decision Maker');
      const jobId = started.job_id;
      setDraftModal({ jobId, leadName: name, leadEmail: lead.email, company: companyName, status: 'generating' });
      setDraftText('');

      let job = null;
      for (let attempt = 0; attempt < 30; attempt += 1) {
        await new Promise(resolve => setTimeout(resolve, 700));
        try {
          job = await getJob(jobId);
          if (job.email_draft || ['pending_approval', 'sent', 'failed'].includes(job.status)) {
            break;
          }
        } catch {}
      }

      if (job?.email_draft) {
        setDraftText(job.email_draft);
        setDraftModal({ jobId, leadName: name, leadEmail: lead.email, company: companyName, status: job.status });
      } else if (job) {
        setDraftModal({ jobId, leadName: name, leadEmail: lead.email, company: companyName, status: job.status, error: job.error || 'Draft generation did not complete.' });
      } else {
        setDraftModal({ jobId, leadName: name, leadEmail: lead.email, company: companyName, status: 'failed', error: 'The draft could not be loaded.' });
      }
      setStats(v => ({...v, pending_approval:v.pending_approval + (job?.status === 'pending_approval' ? 1 : 0)}));
    } catch (err) { setError(err.message); }
    setLoading('');
  };

  const sendDraft = async () => {
    if (!draftModal?.jobId || !draftText) return;
    setDraftSending(true);
    try {
      await approveJob(draftModal.jobId, draftText);
      setDraftModal(v => v ? {...v, status: 'sent'} : v);
      setStats(v => ({...v, emails_sent:v.emails_sent + 1, pending_approval:Math.max(0,v.pending_approval - 1)}));
    } catch (err) {
      setDraftModal(v => v ? {...v, status: 'failed', error: err.message} : v);
    }
    setDraftSending(false);
  };

  const openPendingApproval = async () => {
    setError('');
    try {
      const leads = await listLeads();
      const pending = leads.find(lead => lead.status === 'pending_approval' && lead.email_draft);
      if (!pending) {
        setError('No saved draft is waiting for approval.');
        return;
      }
      setDraftText(pending.email_draft);
      setDraftModal({
        jobId: pending.id,
        leadName: pending.lead_name || 'Decision Maker',
        leadEmail: pending.target_email || '',
        company: pending.target_company || 'Company',
        status: 'pending_approval'
      });
    } catch (err) {
      setError(err.message);
    }
  };

  const openMetric = async (label) => {
    if (label === 'Needs approval') {
      await openPendingApproval();
      return;
    }

    try {
      setMetricModal({ title: label, loading: true, items: [] });
      const [leads, campaigns] = await Promise.all([
        listLeads(),
        label === 'Active campaigns' ? listCampaigns() : Promise.resolve([]),
      ]);

      let items = leads;
      if (label === 'Emails sent') items = leads.filter(lead => lead.status === 'sent');
      if (label === 'Discovered leads') items = leads;
      if (label === 'Active campaigns') items = campaigns;

      setMetricModal({ title: label, loading: false, items });
    } catch (err) {
      setMetricModal({ title: label, loading: false, items: [], error: err.message });
    }
  };

  const metricCards = [
    {label:'Discovered leads', value:stats.total_leads, icon:Users, tone:'violet'},
    {label:'Emails sent', value:stats.emails_sent, icon:Mail, tone:'green'},
    {label:'Needs approval', value:stats.pending_approval, icon:Activity, tone:'amber'},
    {label:'Active campaigns', value:stats.active_campaigns, icon:Zap, tone:'blue'},
  ];

  return (
    <div className="page-content">
      <header className="page-header">
        <div><div className="eyebrow"><span /> Growth workspace</div><h1>Good to see you</h1><p>Build a precise prospect list and turn it into outreach.</p></div>
        <div className="header-actions"><div className="live-pill"><span />Live workspace</div></div>
      </header>

      <section className="metrics-grid">
        {metricCards.map(({label,value,icon:Icon,tone}) => (
          <motion.button
            type="button"
            className="metric-card"
            key={label}
            initial={{opacity:0,y:8}}
            animate={{opacity:1,y:0}}
            onClick={() => openMetric(label)}
          >
            <div className={`metric-icon ${tone}`}><Icon size={19}/></div><div><span>{label}</span><strong>{value}</strong></div>
          </motion.button>
        ))}
      </section>

      <section className="discovery-layout">
        <div className="discovery-builder panel-card">
          <div className="panel-heading"><div><span className="step-number">01</span><h2>Describe your market</h2></div><Sparkles size={18}/></div>
          <form onSubmit={discover}>
            <label className="field-label">Ideal customer profile</label>
            <div className="textarea-wrap"><Target size={18}/><textarea value={icp} onChange={e=>setIcp(e.target.value)} placeholder="Example: Cybersecurity companies with 100–500 employees" /></div>
            <div className="form-row">
              <div><label className="field-label">Location <span>Optional</span></label><div className="input-wrap"><MapPin size={17}/><input value={location} onChange={e=>setLocation(e.target.value)} placeholder="United States" /></div></div>
            </div>
            <label className="field-label">Discovery mode</label>
            <div className="mode-switch">
              <button type="button" className={mode==='guided'?'active':''} onClick={()=>setMode('guided')}><Building2 size={17}/><span><strong>Guided</strong><small>Choose companies, then leads</small></span></button>
              <button type="button" className={mode==='autopilot'?'active':''} onClick={()=>setMode('autopilot')}><Zap size={17}/><span><strong>Autopilot</strong><small>Fast company discovery, then choose a lead</small></span></button>
            </div>
            {error && <div className="inline-error">{error}</div>}
            <button className="primary-button wide" disabled={!icp.trim() || !!loading}>{loading ? <><Loader2 className="spin" size={18}/>{loading}</> : <>Start discovery <ArrowRight size={18}/></>}</button>
          </form>
        </div>

        <div className="discovery-results panel-card">
          <div className="panel-heading"><div><span className="step-number">02</span><h2>Relevant companies</h2></div>{companies.length>0&&<span className="count-pill">{companies.length} found</span>}</div>
          {loading && !companies.length && !leads.length ? (
            <div className="loading-state"><div className="radar"><Search size={24}/></div><h3>Scanning the market</h3><p>{loading}</p></div>
          ) : (
            <CompanyList companies={companies} selected={selectedCompany} onSelect={selectCompany} searched={searched} />
          )}
        </div>

        <div className="lead-panel panel-card">
          <div className="panel-heading"><div><span className="step-number">03</span><h2>Decision-makers</h2></div>{selectedCompany&&<span className="count-pill">{leads.length}</span>}</div>
          <LeadList leads={leads} onGenerate={generate} loading={loading} searched={searched} mode={mode} />
        </div>
      </section>

      {draftModal && <div className="draft-modal">
        <div className="modal-content">
          <div className="modal-header">
            <h3>Outreach draft for {draftModal.leadName}</h3>
            <button className="close-button" onClick={() => setDraftModal(null)}>×</button>
          </div>
          <div className="modal-body">
            {draftModal.status === 'generating' ? (
              <div className="draft-generating"><Loader2 className="spin" size={24}/><strong>Generating personalized draft</strong><span>Researching the prospect and writing outreach...</span></div>
            ) : (
              <>
                <p className="draft-info">Review and edit the outreach email before sending.</p>
                <textarea value={draftText} onChange={e => setDraftText(e.target.value)} />
              </>
            )}
            {draftModal.error && <div className="inline-error">{draftModal.error}</div>}
          </div>
          <div className="modal-footer">
            <button className="secondary-button" onClick={() => setDraftModal(null)}>Close</button>
            {draftModal.status === 'pending_approval' && <button className="primary-button" onClick={sendDraft} disabled={draftSending || !draftText}>{draftSending ? <><Loader2 className="spin" size={18}/>Sending</> : <><Mail size={16}/>Send email</>}</button>}
            {draftModal.status === 'sent' && <button className="primary-button" disabled><CheckCircle2 size={16}/>Sent</button>}
            {draftModal.status === 'generating' && <button className="primary-button" disabled><Loader2 className="spin" size={16}/>Generating</button>}
            {draftModal.status === 'failed' && <button className="primary-button" onClick={() => setDraftModal(null)}>Close draft</button>}
          </div>
        </div>
      </div>}
      {metricModal && <div className="draft-modal">
        <div className="modal-content metric-detail-modal">
          <div className="modal-header"><h3>{metricModal.title}</h3><button className="close-button" onClick={()=>setMetricModal(null)}>×</button></div>
          <div className="modal-body metric-detail-body">
            {metricModal.loading && <div className="draft-generating"><Loader2 className="spin" size={24}/><strong>Loading details</strong></div>}
            {!metricModal.loading && metricModal.error && <div className="inline-error">{metricModal.error}</div>}
            {!metricModal.loading && !metricModal.error && metricModal.items.length === 0 && <div className="empty-state"><div className="empty-icon"><Activity size={22}/></div><h3>No records found</h3><p>There are no items in this category yet.</p></div>}
            {!metricModal.loading && metricModal.items.map((item,index)=>{
              const isCampaign = metricModal.title === 'Active campaigns';
              return <button type="button" className="metric-detail-row" key={item.id||index} onClick={()=>isCampaign?null:setDraftModal(item.status==='pending_approval'?{jobId:item.id,leadName:item.lead_name||'Decision Maker',leadEmail:item.target_email||'',company:item.target_company||'Company',status:'pending_approval'}:null)}>
                <div className="metric-detail-avatar">{isCampaign?(item.name||'C').slice(0,1):(item.lead_name||item.target_company||'L').slice(0,1)}</div>
                <div className="metric-detail-copy"><strong>{isCampaign?item.name:(item.lead_name||'Unknown contact')}</strong><span>{isCampaign?(item.icp||'Campaign'):(item.lead_title||item.target_company||'Lead')}</span><small>{isCampaign?(item.status||'draft'):(item.target_email||'Email unverified')}</small></div>
                {item.status && <span className={`status-badge ${item.status}`}>{item.status.replace('_',' ')}</span>}
              </button>
            })}
          </div>
          <div className="modal-footer"><button className="secondary-button" onClick={()=>setMetricModal(null)}>Close</button></div>
        </div>
      </div>}
    </div>
  );
}

function CompanyList({companies,selected,onSelect,searched}) {
  if (!companies.length) return <EmptyState icon={Building2} title={searched?'No valid matches found':'Companies will appear here'} text={searched?'No verified company results matched this ICP. Try broader criteria or verify the Serper/Hunter integration in Settings.':'Describe an ICP and launch discovery to start mapping the market.'} />;
  return <div className="company-list">{companies.map((company,i)=><motion.button initial={{opacity:0,x:8}} animate={{opacity:1,x:0}} transition={{delay:i*.04}} key={`${company.name}-${i}`} className={`company-row ${selected?.name===company.name?'selected':''}`} onClick={()=>onSelect(company)}><div className="company-logo">{company.name?.slice(0,1)||'C'}</div><div className="company-copy"><strong>{company.name}</strong><span>{company.domain}</span><p>{company.description}</p></div><ChevronRight size={18}/></motion.button>)}</div>;
}

function LeadList({leads,onGenerate,loading,searched,mode}) {
  if (!leads.length) return <EmptyState icon={Users} title={searched?(mode==='autopilot'?'No leads found':'No decision-makers found'):'No decision-makers yet'} text={searched?'No verified or public leadership profiles were found. Try a broader ICP or change the location.':'Select a company or choose Autopilot to discover relevant executives.'} />;
  return <div className="lead-list">{leads.map((lead,i)=>{
    const name=lead.first_name ? `${lead.first_name} ${lead.last_name||''}`.trim() : lead.name||lead.first_name||'Decision Maker';
    return <motion.div initial={{opacity:0,y:6}} animate={{opacity:1,y:0}} transition={{delay:i*.05}} className="lead-row" key={`${name}-${i}`}><div className="lead-avatar">{name.split(' ').map(x=>x[0]).join('').slice(0,2)}</div><div className="lead-copy"><strong>{name}</strong><span>{lead.title||'Executive'}</span><small>{lead.email||'Email unverified'}</small></div><button className="icon-action" onClick={()=>onGenerate(lead)} disabled={!!loading || !lead.email} title="Generate outreach"><Sparkles size={17}/></button></motion.div>
  })}</div>;
}

function EmptyState({icon:Icon,title,text}) { return <div className="empty-state"><div className="empty-icon"><Icon size={22}/></div><h3>{title}</h3><p>{text}</p></div>; }
