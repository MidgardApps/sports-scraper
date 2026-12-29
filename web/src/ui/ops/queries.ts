/** What the operator pages read. Two parts that read the same thing share one request. */
import { useQuery } from "@tanstack/react-query";

import type { Api } from "../../api/client.ts";

export interface OperatorProps {
  api: Api;
}

// The page asks for the jobs, and its tab mounts right after. That is one read, not two.
const FRESH_MS = 5_000;

/** The query key of an answer that only operators get. */
export function operatorQuery(name: string): readonly unknown[] {
  return ["operator", name];
}

function useOperatorQuery<Data>(name: string, read: () => Promise<Data>) {
  return useQuery({ queryKey: operatorQuery(name), queryFn: read, staleTime: FRESH_MS });
}

export function useJobs({ api }: OperatorProps) {
  return useOperatorQuery("jobs", api.adminJobs);
}

export function useRuns({ api }: OperatorProps) {
  return useOperatorQuery("runs", api.adminRuns);
}

export function useDiscoveries({ api }: OperatorProps) {
  return useOperatorQuery("discovery-runs", api.discoveryRuns);
}

export function useReview({ api }: OperatorProps) {
  return useOperatorQuery("review", api.reviewList);
}

export function usePairs({ api }: OperatorProps) {
  return useOperatorQuery("merge-suggestions", api.mergeSuggestions);
}

export function useSubmissions({ api }: OperatorProps) {
  return useOperatorQuery("submissions", api.adminSubmissions);
}

export function useModels({ api }: OperatorProps) {
  return useOperatorQuery("models", api.models);
}

export function useTokens({ api }: OperatorProps) {
  return useOperatorQuery("tokens", api.tokens);
}

export function usePeople({ api }: OperatorProps) {
  return useOperatorQuery("people", api.people);
}

export function useInvitations({ api }: OperatorProps) {
  return useOperatorQuery("invitations", api.invitations);
}

/** How many things of each kind wait for a decision. */
export function useWaiting(props: OperatorProps) {
  const review = useReview(props).data?.total ?? 0;
  const pairs = usePairs(props).data?.length ?? 0;
  const submissions = (useSubmissions(props).data ?? []).filter(
    (item) => item.status === "pending",
  ).length;
  return { review, pairs, submissions, total: review + pairs + submissions };
}
