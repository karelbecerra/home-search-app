import { ChevronLeft, ChevronRight } from "lucide-react";

import { Button } from "@/components/ui/button";

interface PaginationProps {
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
}

/** Previous / "Page X of Y" / Next. Hidden when there are no results. */
export function Pagination({ page, totalPages, onPageChange }: PaginationProps) {
  if (totalPages < 1) return null;
  return (
    <nav aria-label="Pagination" className="mt-5 flex items-center justify-center gap-3">
      <Button
        type="button"
        variant="secondary"
        className="h-9"
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
      >
        <ChevronLeft aria-hidden="true" />
        Previous
      </Button>
      <p className="text-sm" aria-current="page">
        Page {page} of {totalPages}
      </p>
      <Button
        type="button"
        variant="secondary"
        className="h-9"
        disabled={page >= totalPages}
        onClick={() => onPageChange(page + 1)}
      >
        Next
        <ChevronRight aria-hidden="true" />
      </Button>
    </nav>
  );
}
