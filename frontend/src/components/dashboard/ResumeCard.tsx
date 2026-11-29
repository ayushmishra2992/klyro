"use client";

import { useCallback, useEffect, useState } from "react";
import { useDropzone } from "react-dropzone";
import { CheckCircle2, ExternalLink, FileText, Lock, UploadCloud } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { getErrorMessage } from "@/lib/errors";
import { getMyResume, getResumeFile, uploadResume } from "@/services/resume";

const MAX_MB = 5;

interface ResumeCardProps {
  setResumeId: (id: string) => void;
}

interface StoredResume {
  _id: string;
  file_name?: string | null;
  private?: boolean;
}

export default function ResumeCard({ setResumeId }: ResumeCardProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadedFileName, setUploadedFileName] = useState("");
  const [uploading, setUploading] = useState(false);
  const [isPrivate, setIsPrivate] = useState(false);
  const [opening, setOpening] = useState(false);

  const viewResume = async () => {
    // Open the tab synchronously (avoids popup blockers), then point it at
    // a freshly signed link.
    // ("noopener" would make window.open return null, so clear opener instead.)
    const tab = window.open("", "_blank");
    if (tab) tab.opener = null;
    setOpening(true);
    try {
      const { url } = await getResumeFile();
      if (tab) tab.location.href = url;
      else window.location.assign(url);
    } catch (error: unknown) {
      tab?.close();
      toast.error(getErrorMessage(error, "Could not open your resume."));
    } finally {
      setOpening(false);
    }
  };

  const applyResume = useCallback(
    (resume: StoredResume | null) => {
      if (!resume) return;
      setResumeId(resume._id);
      setUploadedFileName(resume.file_name || "resume.pdf");
      setIsPrivate(Boolean(resume.private));
    },
    [setResumeId],
  );

  useEffect(() => {
    let cancelled = false;
    getMyResume()
      .then((resume: StoredResume | null) => {
        if (!cancelled) applyResume(resume);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [applyResume]);

  const onDrop = useCallback((accepted: File[]) => {
    const file = accepted[0];
    if (!file) return;
    if (file.size > MAX_MB * 1024 * 1024) {
      toast.error(`The file is larger than ${MAX_MB} MB.`);
      return;
    }
    setSelectedFile(file);
  }, []);

  const { getRootProps, getInputProps, open, isDragActive } = useDropzone({
    onDrop,
    multiple: false,
    accept: { "application/pdf": [".pdf"] },
    noClick: true,
  });

  const handleUpload = async () => {
    if (!selectedFile) return;
    try {
      setUploading(true);
      const response = await uploadResume(selectedFile);
      setResumeId(response.resume_id);
      setUploadedFileName(selectedFile.name);
      setIsPrivate(true);
      setSelectedFile(null);
      toast.success("Resume uploaded.");
    } catch (error: unknown) {
      toast.error(getErrorMessage(error, "Upload failed."));
    } finally {
      setUploading(false);
    }
  };

  const uploaded = Boolean(uploadedFileName) && !selectedFile;

  return (
    <section className="k-card p-6" aria-labelledby="resume-heading">
      <div className="mb-5 flex items-center gap-3">
        <div className="rounded-xl bg-primary/10 p-2.5">
          <FileText className="h-5 w-5 text-brand" />
        </div>
        <div>
          <h2 id="resume-heading" className="text-lg font-semibold">
            Resume
          </h2>
          <p className="text-sm text-muted-foreground">PDF with selectable text, up to {MAX_MB} MB.</p>
        </div>
      </div>

      <div
        {...getRootProps()}
        className={`rounded-xl border-2 border-dashed p-6 text-center transition-colors ${
          isDragActive ? "border-primary bg-primary/5" : "border-border"
        }`}
      >
        <input {...getInputProps()} aria-label="Resume PDF" />
        <UploadCloud className="mx-auto mb-2 h-8 w-8 text-brand" />
        <p className="text-sm font-medium">Drag and drop your PDF here</p>
        <p className="mt-1 text-xs text-muted-foreground">or choose a file below</p>
      </div>

      {(selectedFile || uploadedFileName) && (
        <div className="mt-4 flex items-center justify-between gap-3 rounded-xl bg-secondary p-3 text-sm">
          <span className="truncate font-medium">{selectedFile?.name || uploadedFileName}</span>
          {selectedFile ? (
            <span className="shrink-0 text-muted-foreground">{(selectedFile.size / 1024 / 1024).toFixed(2)} MB</span>
          ) : (
            <span className="flex shrink-0 items-center gap-1 text-success">
              <CheckCircle2 className="h-4 w-4" /> Uploaded
              {isPrivate && (
                <span className="ml-2 inline-flex items-center gap-1 text-xs text-muted-foreground" title="Only you can open this file">
                  <Lock className="h-3 w-3" aria-hidden /> Private
                </span>
              )}
            </span>
          )}
        </div>
      )}

      <div className="mt-4 flex gap-2">
        {selectedFile ? (
          <>
            <Button className="h-10 flex-1" onClick={handleUpload} disabled={uploading}>
              {uploading ? "Uploading…" : "Upload resume"}
            </Button>
            <Button variant="outline" className="h-10" onClick={() => setSelectedFile(null)} disabled={uploading}>
              Cancel
            </Button>
          </>
        ) : (
          <>
            <Button variant={uploaded ? "outline" : "default"} className="h-10 flex-1" onClick={open}>
              {uploaded ? "Replace resume" : "Choose resume"}
            </Button>
            {uploaded && (
              <Button variant="outline" className="h-10" onClick={viewResume} disabled={opening}>
                <ExternalLink className="mr-1.5 h-4 w-4" />
                {opening ? "Opening…" : "View"}
              </Button>
            )}
          </>
        )}
      </div>
    </section>
  );
}
