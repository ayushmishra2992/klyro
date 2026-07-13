"use client";

import { useCallback, useEffect, useState } from "react";
import { useDropzone } from "react-dropzone";
import { FileText, UploadCloud } from "lucide-react";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { uploadResume, getMyResume } from "@/services/resume";

interface ResumeCardProps {
  setResumeId: React.Dispatch<React.SetStateAction<string>>;
}

export default function ResumeCard({ setResumeId }: ResumeCardProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadedFileName, setUploadedFileName] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploaded, setUploaded] = useState(false);

  const loadResume = async () => {
    try {
      const resume = await getMyResume();

      if (!resume) return;

      setResumeId(resume._id);
      setUploaded(true);
      setUploadedFileName(
        resume.file_name ?? resume.file_url.split("/").pop() ?? "Resume.pdf",
      );
    } catch {
      // User hasn't uploaded a resume yet.
    }
  };
  useEffect(() => {
    loadResume();
  }, []);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setSelectedFile(acceptedFiles[0]);
      setUploaded(false);
    }
  }, []);

  const { getRootProps, getInputProps, open } = useDropzone({
    onDrop,
    multiple: false,
    accept: {
      "application/pdf": [".pdf"],
    },
    noClick: true,
  });

  const handleUpload = async () => {
    if (!selectedFile) return;

    try {
      setUploading(true);

      const response = await uploadResume(selectedFile);

      setResumeId(response.resume_id);

      setUploaded(true);

      setUploadedFileName(selectedFile.name);

      setSelectedFile(null);

      await loadResume();

      toast.success("Resume uploaded successfully");
    } catch (error: any) {
      toast.error(error?.response?.data?.detail ?? "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="rounded-2xl border border-border bg-card p-6">
      <div className="mb-5 flex items-center gap-3">
        <div className="rounded-xl bg-primary/10 p-3">
          <FileText className="h-6 w-6 text-primary" />
        </div>

        <div>
          <h2 className="text-lg font-semibold">Resume</h2>

          <p className="text-sm text-muted-foreground">
            Upload your latest resume
          </p>
        </div>
      </div>

      <div
        {...getRootProps()}
        className="cursor-pointer rounded-xl border-2 border-dashed border-border p-8 text-center transition hover:border-primary"
      >
        <input {...getInputProps()} />

        <UploadCloud className="mx-auto mb-3 h-10 w-10 text-primary" />

        <p className="font-medium">Drag & Drop PDF Here</p>

        <p className="mt-1 text-sm text-muted-foreground">
          or click Browse below
        </p>
      </div>

      {(selectedFile || uploaded) && (
        <div className="mt-4 rounded-xl bg-secondary/20 p-3">
          <p className="font-medium">
            📄 {selectedFile?.name || uploadedFileName}
          </p>

          {selectedFile && (
            <p className="text-sm text-muted-foreground">
              {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
            </p>
          )}

          {uploaded && !selectedFile && (
            <p className="text-sm text-green-600">Uploaded Successfully</p>
          )}
        </div>
      )}

      <Button
        className="mt-5 w-full text-white"
        onClick={() => {
          if (uploaded) {
            open();
            return;
          }

          if (selectedFile) {
            handleUpload();
          } else {
            open();
          }
        }}
        disabled={uploading}
      >
        {uploading
          ? "Uploading..."
          : uploaded
            ? "Replace Resume"
            : selectedFile
              ? "Upload Resume"
              : "Choose Resume"}
      </Button>
    </div>
  );
}
