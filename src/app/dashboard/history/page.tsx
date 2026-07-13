"use client";

import { Button } from "@/components/ui/button";
import { Calendar, Clock, Eye, RotateCcw, Trash2, Search } from "lucide-react";
import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { useEffect } from "react";
import {
  getMyInterviews,
  deleteInterview,
  createInterview,
} from "@/services/interview";
import { toast } from "sonner";

export default function HistoryPage() {
  const router = useRouter();

  const [search, setSearch] = useState("");

  const [interviews, setInterviews] = useState<any[]>([]);

  const [loading, setLoading] = useState(true);

  const filteredInterviews = useMemo(() => {
    return interviews.filter((item) =>
      item.title.toLowerCase().includes(search.toLowerCase()),
    );
  }, [interviews, search]);

  const loadInterviews = async () => {
    try {
      const data = await getMyInterviews();

      setInterviews(data);
    } catch {
      toast.error("Failed to load interviews.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInterviews();
  }, []);

  const handleDelete = async (id: string) => {
    try {
      await deleteInterview(id);

      toast.success("Interview deleted.");

      loadInterviews();
    } catch {
      toast.error("Delete failed.");
    }
  };

  if (loading) {
    return (
      <div className="flex h-[70vh] items-center justify-center">
        <p>Loading interviews...</p>
      </div>
    );
  }

  return (
    <main className="mx-auto max-w-7xl space-y-8">
      {/* Header */}

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-4xl font-bold">Interview History</h1>

          <p className="mt-2 text-muted-foreground">
            Review all your previous AI interviews.
          </p>
        </div>

        <div className="relative w-80">
          <Search className="absolute left-4 top-3.5 h-5 w-5 text-muted-foreground" />

          <input
            className="w-full rounded-xl border border-border bg-card py-3 pl-11 pr-4 outline-none"
            placeholder="Search interview..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      {/* Stats */}

      <div className="grid gap-6 grid-cols-3">
        <div className="rounded-3xl border border-border bg-card p-8">
          <h2 className="text-4xl font-bold">{interviews.length}</h2>

          <p className="mt-2 text-muted-foreground">Total Interviews</p>
        </div>

        <div className="rounded-3xl border border-border bg-card p-8">
          <h2 className="text-4xl font-bold">
            {interviews.length
              ? Math.round(
                  interviews.reduce(
                    (sum, interview) => sum + Number(interview.score || 0),
                    0,
                  ) / interviews.length,
                )
              : 0}
          </h2>

          <p className="mt-2 text-muted-foreground">Average Score</p>
        </div>

        <div className="rounded-3xl border border-border bg-card p-8">
          <h2 className="text-4xl font-bold">
            {interviews.length > 0
              ? Math.round(
                  interviews.reduce((sum, i) => sum + Number(i.score ?? 0), 0) /
                    interviews.length,
                )
              : 0}
          </h2>

          <p className="mt-2 text-muted-foreground">Best Score</p>
        </div>
      </div>

      {/* Cards */}

      <div className="space-y-6">
        {filteredInterviews.map((interview) => (
          <div
            key={interview.interview_id}
            className="rounded-3xl border border-border bg-card p-8 transition hover:shadow-lg"
          >
            <div className="flex items-start justify-between">
              <div>
                <h2 className="text-2xl font-semibold">{interview.title}</h2>

                <div className="mt-5 flex flex-wrap gap-5 text-sm text-muted-foreground">
                  <span className="flex items-center gap-2">
                    <Calendar size={16} />

                    {interview.created_at}
                  </span>

                  <span className="flex items-center gap-2">
                    <Clock size={16} />
                    {interview.duration} min
                  </span>

                  <span>{interview.difficulty}</span>

                  <span
                    className={`rounded-full px-3
    ${
      interview.status === "completed"
        ? "bg-green-500/10 text-green-500"
        : interview.status === "in_progress"
          ? "bg-yellow-500/10 text-yellow-500"
          : "bg-blue-500/10 text-blue-500"
    }`}
                  >
                    {interview.status}
                  </span>
                </div>
              </div>

              <div className="text-right">
                <h3 className="text-5xl font-bold text-primary ">
                  {interview.score ?? "--"}
                </h3>

                <p className="text-muted-foreground pt-1">Overall Score</p>
              </div>
            </div>

            <div className="mt-8 flex flex-wrap gap-8">
              <Button
                onClick={() => {
                  if (interview.status === "completed") {
                    router.push(`/dashboard/report/${interview.interview_id}`);
                  } else {
                    router.push(
                      `/dashboard/interview/${interview.interview_id}`,
                    );
                  }
                }}
              >
                <Eye className="mr-1 h-4 w-4" />

                {interview.status === "completed"
                  ? "View Report"
                  : "Resume Interview"}
              </Button>

              <Button variant="secondary">
                <RotateCcw className="mr-2 h-4 w-4" />
                Retake Interview
              </Button>

              <AlertDialog>
                <AlertDialogTrigger
                  render={
                    <Button
                      variant="destructive"
                      className="border border-border dark:border-none px-3 hover:bg-red-600/10 text-red-600"
                    >
                      <Trash2 className="mr-2 h-4 w-4" />
                      Delete
                    </Button>
                  }
                />

                <AlertDialogContent className="bg-background text-foreground">
                  <AlertDialogHeader className="items-center text-center">
                    <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-red-500/10">
                      <Trash2 className="h-8 w-8 text-red-500" />
                    </div>

                    <AlertDialogTitle className="text-2xl">
                      Delete Interview?
                    </AlertDialogTitle>

                    <AlertDialogDescription>
                      This interview and its AI report will be permanently
                      removed from your account.
                    </AlertDialogDescription>
                  </AlertDialogHeader>

                  <AlertDialogFooter>
                    <AlertDialogCancel>Cancel</AlertDialogCancel>

                    <AlertDialogAction
                      className="bg-red-600 hover:bg-red-700 text-white cursor-pointer"
                      onClick={() => {
                        handleDelete(interview.interview_id);

                        // Later:
                        // handleDelete(interview.interview_id)
                      }}
                    >
                      Delete
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          </div>
        ))}
      </div>
    </main>
  );
}
