import { Suspense } from "react";

import { Header } from "@/components/Header";
import { SearchAssistantPreview } from "@/components/SearchAssistantPreview";
import { SearchExperience } from "@/components/SearchExperience";
import { SearchSkeleton } from "@/components/SearchSkeleton";

export default function Home() {
  return (
    <>
      <Header />
      <main className="mx-auto w-full max-w-[1180px] flex-1 px-4 pt-8 pb-12 sm:px-6">
        <p className="eyebrow">Property discovery</p>
        <h1 className="mt-1 text-[32px] leading-tight font-bold sm:text-[40px]">
          Find a place that fits.
        </h1>
        <p className="mt-2 max-w-[62ch] text-muted-foreground">
          Search homes by city, price, bedrooms and keywords. Add a target budget or a location to
          rank homes by price fit or distance; newer listings rank higher.
        </p>

        <SearchAssistantPreview />

        <Suspense fallback={<SearchSkeleton />}>
          <SearchExperience />
        </Suspense>
      </main>
    </>
  );
}
