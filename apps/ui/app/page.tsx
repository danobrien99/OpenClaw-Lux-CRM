import { apiGet } from "@/lib/api";

type DashboardPayload = {
  asof: string;
  metrics: {
    leads_total: number;
    leads_by_stage: Record<string, number>;
    clients_total: number;
    active_projects: number;
    pipeline_value: number;
    proposals_outstanding: number;
    contracts_pending: number;
    open_tasks: number;
    overdue_follow_ups: number;
  };
  leads: Array<{ lead_id: string; company_name: string; contact_name: string; stage: string; source: string }>;
  clients: Array<{ client_id: string; name: string; industry?: string | null; status: string }>;
  projects: Array<{ project_id: string; name: string; service_line: string; stage: string; status: string }>;
  proposals: Array<{ proposal_id: string; title: string; amount: number; status: string }>;
  tasks: Array<{ task_id: string; title: string; owner?: string | null; status: string; priority: string }>;
};

const pipelineStages = ["new", "qualified", "proposal", "negotiation", "won", "lost"];

async function getDashboard(): Promise<DashboardPayload | null> {
  try {
    return await apiGet<DashboardPayload>("/agency/dashboard");
  } catch {
    return null;
  }
}

export default async function HomePage() {
  const data = await getDashboard();

  return (
    <>
      <section className="heroSection">
        <div className="heroInner">
          <p className="heroKicker">Lux Design Command Center</p>
          <h1 className="heroTitle">Design Agency CRM Workflow</h1>
          <p className="heroBody">
            Lead intake, client profiles, project execution, proposals, contracts, follow-ups, and operational metrics in one place.
          </p>
        </div>
      </section>

      {!data && (
        <section className="dashboardSection">
          <h2 className="sectionTitle">Dashboard unavailable</h2>
          <p className="muted">Start API on port 8000 and open /v1/agency/dashboard.</p>
        </section>
      )}

      {data && (
        <>
          <section className="servicesSection fullBleedSection">
            <p className="sectionEyebrow">KPI Snapshot</p>
            <h2 className="sectionTitle">Agency Metrics</h2>
            <div className="serviceGrid">
              {[
                ["Pipeline Value", `$${data.metrics.pipeline_value.toLocaleString()}`],
                ["Active Projects", String(data.metrics.active_projects)],
                ["Open Tasks", String(data.metrics.open_tasks)],
                ["Pending Contracts", String(data.metrics.contracts_pending)],
              ].map(([label, value]) => (
                <article className="serviceCard" key={label}>
                  <h3>{value}</h3>
                  <p>{label}</p>
                </article>
              ))}
            </div>
          </section>

          <section className="projectsSection">
            <p className="sectionEyebrow">Pipeline</p>
            <h2 className="sectionTitle">Lead Stages</h2>
            <div className="serviceGrid">
              {pipelineStages.map((stage) => (
                <article className="serviceCard" key={stage}>
                  <h3>{data.metrics.leads_by_stage[stage] ?? 0}</h3>
                  <p>{stage}</p>
                </article>
              ))}
            </div>
          </section>

          <section className="dashboardSection">
            <p className="sectionEyebrow">Lead Intake</p>
            <h2 className="sectionTitle">Recent Leads</h2>
            {data.leads.map((lead) => (
              <article className="serviceCard" key={lead.lead_id}>
                <p>{lead.company_name}</p>
                <p className="muted">{lead.contact_name}</p>
                <p className="muted">{lead.source} · {lead.stage}</p>
              </article>
            ))}
          </section>

          <section className="dashboardSection">
            <p className="sectionEyebrow">Delivery</p>
            <h2 className="sectionTitle">Projects, Proposals, Tasks</h2>
            <p className="muted">Projects: {data.projects.length} · Proposals: {data.proposals.length} · Tasks: {data.tasks.length}</p>
          </section>
        </>
      )}
    </>
  );
}
