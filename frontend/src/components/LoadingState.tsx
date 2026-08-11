export default function LoadingState({ count = 6 }: { count?: number }) {
  return (
    <div className="grid gap-4">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="animate-pulse rounded-lg border border-gray-200 bg-white p-5">
          <div className="h-5 w-2/3 rounded bg-gray-200 mb-3" />
          <div className="h-4 w-1/3 rounded bg-gray-200 mb-4" />
          <div className="flex gap-2 mb-3">
            <div className="h-6 w-20 rounded-full bg-gray-200" />
            <div className="h-6 w-16 rounded-full bg-gray-200" />
            <div className="h-6 w-24 rounded-full bg-gray-200" />
          </div>
          <div className="h-4 w-full rounded bg-gray-100" />
          <div className="h-4 w-4/5 rounded bg-gray-100 mt-1" />
        </div>
      ))}
    </div>
  );
}
