"use client";

import { type FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  FILTER_FIELDS,
  type FieldErrors,
  type FilterDraft,
  type FilterField,
  type SearchFilters,
} from "@/lib/search/types";
import { EMPTY_DRAFT, draftFromFilters, validateDraft } from "@/lib/search/validate";

const ALL_CITIES = "__all__";

interface FilterPanelProps {
  /** The applied filters; the form starts from these (remount with a new key to re-sync). */
  applied: SearchFilters;
  cities: string[];
  citiesFailed?: boolean;
  /** Field errors from the API for the current search. */
  serverErrors?: FieldErrors;
  onApply: (values: SearchFilters) => void;
  onReset: () => void;
}

/**
 * Draft state lives here and only reaches the URL on Apply (design D-5). Client validation
 * mirrors the server's rules; server errors for the current search are shown on their field.
 */
export function FilterPanel({
  applied,
  cities,
  citiesFailed = false,
  serverErrors = {},
  onApply,
  onReset,
}: FilterPanelProps) {
  const [draft, setDraft] = useState<FilterDraft>(() => draftFromFilters(applied));
  const [errors, setErrors] = useState<FieldErrors>({});

  const set = (field: FilterField, value: string) => setDraft((d) => ({ ...d, [field]: value }));
  const errorFor = (field: FilterField) => errors[field] ?? serverErrors[field];

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = validateDraft(draft);
    if (!result.ok) {
      setErrors(result.errors);
      const first = FILTER_FIELDS.find((field) => result.errors[field]);
      if (first) event.currentTarget.querySelector<HTMLElement>(`#filter-${first}`)?.focus();
      return;
    }
    setErrors({});
    onApply(result.values);
  }

  function handleReset() {
    setDraft(EMPTY_DRAFT);
    setErrors({});
    onReset();
  }

  const cityOptions =
    draft.city && !cities.includes(draft.city) ? [draft.city, ...cities] : cities;

  const field = (name: FilterField) => {
    const error = errorFor(name);
    return {
      id: `filter-${name}`,
      "aria-invalid": error ? true : undefined,
      "aria-describedby": error ? `filter-${name}-error` : undefined,
    };
  };

  const numberInput = (name: FilterField, label: string, placeholder: string) => (
    <div className="min-w-0">
      <Label htmlFor={`filter-${name}`} className="mb-1 text-xs font-semibold">
        {label}
      </Label>
      <Input
        {...field(name)}
        inputMode="numeric"
        autoComplete="off"
        placeholder={placeholder}
        value={draft[name]}
        onChange={(e) => set(name, e.target.value)}
        className="h-10 bg-card"
      />
      <FieldError name={name} message={errorFor(name)} />
    </div>
  );

  return (
    <section
      aria-labelledby="filters-heading"
      className="rounded-panel border bg-card p-5 shadow-panel"
    >
      <p className="eyebrow">Traditional search</p>
      <h2 id="filters-heading" className="mb-3 text-[21px] font-bold">
        Filters
      </h2>
      <form role="search" aria-label="Filter listings" noValidate onSubmit={handleSubmit}>
        <div className="space-y-3">
          <div>
            <Label htmlFor="filter-city" className="mb-1 text-xs font-semibold">
              City
            </Label>
            <Select
              value={draft.city || ALL_CITIES}
              onValueChange={(value) => set("city", value === ALL_CITIES ? "" : value)}
            >
              <SelectTrigger {...field("city")} className="h-10 w-full bg-card">
                <SelectValue />
              </SelectTrigger>
              <SelectContent position="popper">
                <SelectItem value={ALL_CITIES}>All cities</SelectItem>
                {cityOptions.map((city) => (
                  <SelectItem key={city} value={city}>
                    {city}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <FieldError name="city" message={errorFor("city")} />
            {citiesFailed && !errorFor("city") && (
              <p className="mt-1 text-xs text-muted-foreground">
                Couldn&apos;t load the city list; all cities are searched.
              </p>
            )}
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            {numberInput("minPrice", "Min price", "Any")}
            {numberInput("maxPrice", "Max price", "Any")}
          </div>
          <div className="grid grid-cols-2 gap-2.5">
            {numberInput("minBedrooms", "Min bedrooms", "Any")}
            {numberInput("targetBudget", "Target budget", "e.g. 500000")}
          </div>

          <div>
            <Label htmlFor="filter-keyword" className="mb-1 text-xs font-semibold">
              Description keyword
            </Label>
            <Input
              {...field("keyword")}
              autoComplete="off"
              placeholder="e.g. Metro"
              value={draft.keyword}
              onChange={(e) => set("keyword", e.target.value)}
              className="h-10 bg-card"
            />
            <FieldError name="keyword" message={errorFor("keyword")} />
          </div>

          <div>
            <Label htmlFor="filter-near" className="mb-1 text-xs font-semibold">
              Near (city or zip)
            </Label>
            <Input
              {...field("near")}
              list="filter-near-suggestions"
              autoComplete="off"
              placeholder="e.g. Vienna or 22180"
              value={draft.near}
              onChange={(e) => set("near", e.target.value)}
              className="h-10 bg-card"
            />
            <datalist id="filter-near-suggestions">
              {cities.map((city) => (
                <option key={city} value={city} />
              ))}
            </datalist>
            <FieldError name="near" message={errorFor("near")} />
          </div>
          <p className="text-xs text-muted-foreground">
            A target budget ranks homes by how close their price is to it; a location ranks closer
            homes higher. Neither one hides any homes.
          </p>
        </div>

        <div className="mt-4 grid gap-2">
          <Button type="submit" className="h-10 font-semibold">
            Apply Filters
          </Button>
          <Button type="button" variant="secondary" className="h-10 font-semibold" onClick={handleReset}>
            Reset Filters
          </Button>
        </div>
      </form>
    </section>
  );
}

function FieldError({ name, message }: { name: FilterField; message?: string }) {
  if (!message) return null;
  return (
    <p id={`filter-${name}-error`} className="mt-1 text-xs font-medium text-destructive">
      {message}
    </p>
  );
}
