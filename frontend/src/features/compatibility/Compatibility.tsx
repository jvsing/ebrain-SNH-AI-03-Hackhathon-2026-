import PageHeader from "../../components/PageHeader";
import compatibility from "../../content/compatibility.json";

export default function Compatibility() {
  return <div className="stack page-stack">
    <PageHeader title="Compatibility" purpose={compatibility.summary} />
    <div className="scroll-table">
      <table>
        <caption>Platform verification</caption>
        <thead><tr><th scope="col">Capability</th>{compatibility.platforms.map((name) => <th scope="col" key={name}>{name}</th>)}</tr></thead>
        <tbody>{compatibility.capabilities.map(([name, ...statuses]) => <tr key={name}>
          <th scope="row">{name}</th>{statuses.map((status, index) => <td key={index}>{status}</td>)}
        </tr>)}</tbody>
      </table>
    </div>
  </div>;
}
