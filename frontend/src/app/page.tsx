import { EdmsShell } from "../components/EdmsShell";
import { MoneyFlow } from "../features/money-flow/money-flow";

export default function Page() {
  return (
    <EdmsShell>
      <MoneyFlow />
    </EdmsShell>
  );
}
