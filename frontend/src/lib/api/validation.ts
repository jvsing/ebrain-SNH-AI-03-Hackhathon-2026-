import { isRecordId } from "../links";
import shapes from "./responses.json";

type Shape = {
  $ref?: string;
  type?: string;
  format?: string;
  required?: string[];
  enum?: unknown[];
  const?: unknown;
  properties?: Record<string, Shape>;
  items?: Shape;
  additionalProperties?: Shape | boolean;
  anyOf?: Shape[];
};

const schemas: Record<string, Shape> = shapes.schemas;
const responses: Record<string, Shape> = shapes.responses;

function matches(value: unknown, schema: Shape): boolean {
  if (schema.$ref) return matches(value, schemas[schema.$ref.split("/").at(-1)!]);
  if (schema.anyOf) return schema.anyOf.some((variant) => matches(value, variant));
  if (schema.enum && !schema.enum.includes(value)) return false;
  if (schema.const !== undefined && schema.const !== value) return false;
  switch (schema.type) {
    case "null": return value === null;
    case "boolean": return typeof value === "boolean";
    case "integer": return Number.isInteger(value);
    case "number": return typeof value === "number" && Number.isFinite(value);
    case "string":
      if (typeof value !== "string") return false;
      if (schema.format === "uuid") return isRecordId(value);
      if (schema.format === "date-time") return Number.isFinite(Date.parse(value));
      return true;
    case "array": return Array.isArray(value) && (!schema.items || value.every((item) => matches(item, schema.items!)));
    case "object": {
      if (value === null || typeof value !== "object" || Array.isArray(value)) return false;
      if (schema.required?.some((name) => !Object.hasOwn(value, name))) return false;
      const properties = schema.properties ?? {};
      return Object.entries(value).every(([name, item]) => {
        if (Object.hasOwn(properties, name)) return matches(item, properties[name]);
        const extra = schema.additionalProperties;
        return typeof extra === "object" ? matches(item, extra) : extra !== false;
      });
    }
    default: return true;
  }
}

export function validResponse(operation: string, value: unknown) {
  return !!responses[operation] && matches(value, responses[operation]);
}
