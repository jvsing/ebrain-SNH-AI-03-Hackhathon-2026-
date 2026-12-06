import { Fragment, type ReactNode } from "react";
import Disclosure from "./Disclosure";

export type Detail = { label: string; value: ReactNode };

export default function TechnicalDetails({ items, title = "Technical details" }: {
  items: Detail[]; title?: string;
}) {
  return <Disclosure title={title}>
    <dl className="technical-details">
      {items.map(({ label, value }) => <Fragment key={label}><dt>{label}</dt><dd>{value}</dd></Fragment>)}
    </dl>
  </Disclosure>;
}
