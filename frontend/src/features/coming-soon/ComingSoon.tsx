import PageHeader from "../../components/PageHeader";
import features from "../../content/coming-soon.json";

export default function ComingSoon() {
  return <div className="stack page-stack">
    <PageHeader title="Coming soon" purpose="Planned capabilities" />
    {[...new Set(features.map((feature) => feature.group))].map((group) => <section className="stack" key={group}>
      <h2>{group}</h2>
      {features.filter((feature) => feature.group === group).map((feature) => <article className="card" key={feature.name}>
        <h3>{feature.name}</h3>
        <p className="muted">◌ Coming in an upcoming MVP.</p>
        <p><strong>What it will do</strong> · {feature.does}</p>
        <p><strong>Example</strong> · {feature.example}</p>
        <p><strong>What to expect</strong> · {feature.expect}</p>
        <p><strong>Why it is not available</strong> · {feature.why}</p>
      </article>)}
    </section>)}
  </div>;
}
