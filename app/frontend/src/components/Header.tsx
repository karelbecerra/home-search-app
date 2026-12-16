import { House } from "lucide-react";

export function Header() {
  return (
    <header className="bg-header text-header-foreground">
      <div className="mx-auto flex max-w-[1180px] items-center gap-2 px-6 py-5">
        <House aria-hidden="true" className="size-6" strokeWidth={2.25} />
        <span className="text-[23px] font-bold tracking-[-1px]">Home Search</span>
      </div>
    </header>
  );
}
