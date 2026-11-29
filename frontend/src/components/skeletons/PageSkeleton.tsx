import { Skeleton } from "@/components/ui/skeleton";

export default function PageSkeleton() {
  return (
    <div className="space-y-8">
      <Skeleton className="h-10 w-72" />

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <Skeleton key={i} className="h-40 rounded-3xl" />
        ))}
      </div>

      <Skeleton className="h-80 rounded-3xl" />
    </div>
  );
}
