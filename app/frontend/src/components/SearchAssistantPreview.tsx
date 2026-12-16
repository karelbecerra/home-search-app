import { Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

/**
 * Phase 2 visual preview only (design D-7). A server component with no props, state or
 * handlers, and deliberately no <form>: nothing here can send a request.
 */
export function SearchAssistantPreview() {
  return (
    <section
      aria-labelledby="assistant-heading"
      className="mt-6 rounded-panel border border-dashed border-input bg-card/60 p-5"
    >
      <div className="flex flex-wrap items-center gap-2">
        <Sparkles aria-hidden="true" className="size-4 text-eyebrow" />
        <h2 id="assistant-heading" className="text-[17px] font-bold">
          Search Assistant
        </h2>
        <Badge variant="secondary" id="assistant-status" className="font-semibold">
          Coming in Phase 2
        </Badge>
      </div>
      <p className="mt-2 max-w-[70ch] text-sm text-muted-foreground">
        Describe the home you want in your own words, and the assistant will turn it into
        filters for you. It isn&apos;t available yet: for now, use the filters below.
      </p>
      <blockquote className="mt-3 border-l-2 border-border pl-3 text-sm text-muted-foreground italic">
        &ldquo;Find me a 3-bedroom home in Vienna under $500,000 near Metro.&rdquo;
      </blockquote>
      <fieldset disabled aria-describedby="assistant-status" className="mt-4 flex gap-2 opacity-60">
        <legend className="sr-only">Search Assistant message (not available yet)</legend>
        <Input
          disabled
          aria-label="Message to the Search Assistant"
          placeholder="Describe your ideal home…"
          className="h-10 min-w-0 flex-1 bg-card"
        />
        <Button type="button" disabled className="h-10 px-5">
          Send
        </Button>
      </fieldset>
    </section>
  );
}
