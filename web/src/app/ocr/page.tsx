// AEROFILE — Local Browser OCR & Document Text Extraction (Tesseract.js, Zero Server Upload)
"use client";
import { useState } from "react";
import { ScanText, Download, Monitor, Loader2, Copy } from "lucide-react";
import toast from "react-hot-toast";

import { Button, Card, Badge, SectionHeader } from "@/components/ui";
import { triggerBlobDownload } from "@/lib/localProcessor";
import { addConversionHistory } from "@/lib/history";

declare global {
  interface Window {
    Tesseract?: any;
  }
}

const LANGUAGES = [
  { code: "eng", label: "English" },
  { code: "spa", label: "Spanish" },
  { code: "fra", label: "French" },
  { code: "deu", label: "German" },
  { code: "jpn", label: "Japanese" },
  { code: "chi_sim", label: "Chinese (Simplified)" },
  { code: "kor", label: "Korean" },
];

async function loadTesseract(): Promise<any> {
  if (window.Tesseract) return window.Tesseract;
  await new Promise<void>((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js";
    s.async = true;
    s.onload = () => resolve();
    s.onerror = () => reject(new Error("Could not load Tesseract.js OCR engine."));
    document.head.appendChild(s);
  });
  return window.Tesseract;
}

export default function OcrPage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [lang, setLang] = useState("eng");
  const [progress, setProgress] = useState(0);
  const [statusText, setStatusText] = useState("");
  const [busy, setBusy] = useState(false);
  const [extracted, setExtracted] = useState("");

  const handleFile = (f: File | undefined) => {
    if (!f) return;
    if (!f.type.startsWith("image/")) {
      toast.error("Local browser OCR supports image files (PNG, JPG, WEBP, BMP). For text-based PDFs, use Converter → PDF to TXT.");
      return;
    }
    setFile(f);
    setPreview(URL.createObjectURL(f));
    setExtracted("");
    setProgress(0);
  };

  const runOcr = async () => {
    if (!file) return;
    setBusy(true);
    setProgress(0);
    setStatusText("Initializing local Tesseract OCR engine...");
    try {
      const Tesseract = await loadTesseract();
      const result = await Tesseract.recognize(file, lang, {
        logger: (m: { status?: string; progress?: number }) => {
          if (m.status) setStatusText(m.status);
          if (typeof m.progress === "number") setProgress(Math.round(m.progress * 100));
        },
      });
      const text = (result?.data?.text || "").trim();
      setExtracted(text);
      addConversionHistory({
        originalFilename: file.name,
        outputFilename: `${file.name.replace(/\.[^.]+$/, "")}_ocr.txt`,
        conversionType: `OCR (${lang.toUpperCase()})`,
        status: "completed",
        processingMode: "local",
        sizeBytes: text.length,
      });
      toast.success("OCR extraction complete!");
    } catch (e: any) {
      toast.error(e?.message || "OCR failed.");
    } finally {
      setBusy(false);
      setStatusText("");
    }
  };

  const exportDoc = () => {
    if (!extracted || !file) return;
    const htmlDoc = `<!DOCTYPE html><html><head><meta charset="utf-8"><title>${file.name} OCR</title></head><body><pre style="font-family:sans-serif;white-space:pre-wrap;">${extracted.replace(/</g, "&lt;")}</pre></body></html>`;
    const stem = file.name.replace(/\.[^.]+$/, "") || "ocr";
    triggerBlobDownload(new Blob([htmlDoc], { type: "application/msword" }), `${stem}_ocr.doc`);
  };

  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-5xl mx-auto space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <SectionHeader
          title="OCR Text Extraction"
          subtitle="Extract text from images locally in your browser using Tesseract.js — zero server upload."
        />
        <Badge variant="success" className="self-start sm:self-auto flex items-center gap-1.5">
          <Monitor size={12} /> Browser Local · Private
        </Badge>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-5 space-y-4">
          <label className="block border border-dashed border-[#37333E] hover:border-[#B9A0E6] rounded-xl p-6 text-center cursor-pointer transition-colors">
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => handleFile(e.target.files?.[0])}
            />
            <ScanText size={28} className="mx-auto text-[#B9A0E6] mb-2" />
            <p className="text-sm font-medium text-[#F6F3EF]">
              {file ? file.name : "Select an image or scanned page"}
            </p>
            <p className="text-xs text-[#A39BA9] mt-1">PNG, JPG, WEBP, BMP · Processed 100% on-device</p>
          </label>

          <div className="flex flex-wrap items-center gap-3">
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="bg-[#09090B] border border-[#37333E] rounded-xl px-3 py-2 text-sm text-[#F6F3EF]"
            >
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>{l.label}</option>
              ))}
            </select>

            <Button onClick={runOcr} disabled={!file || busy}>
              {busy ? <Loader2 size={15} className="animate-spin" /> : <ScanText size={15} />}
              {busy ? `Recognizing (${progress}%)` : "Extract Text"}
            </Button>
          </div>

          {busy && (
            <div className="space-y-1.5">
              <div className="h-2 bg-[#09090B] rounded-full overflow-hidden border border-[#37333E]/60">
                <div className="h-full bg-[#B9A0E6] transition-all" style={{ width: `${progress}%` }} />
              </div>
              <p className="text-[11px] font-mono text-[#A39BA9]">{statusText}</p>
            </div>
          )}

          {preview && (
            <div className="bg-[#09090B] border border-[#37333E]/60 rounded-xl p-3 flex justify-center max-h-64 overflow-hidden">
              <img src={preview} alt="OCR source" className="max-h-56 object-contain rounded" />
            </div>
          )}
        </Card>

        <Card className="p-5 space-y-4 flex flex-col">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-[#F6F3EF]">Extracted Text</h3>
            {extracted && (
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => { navigator.clipboard.writeText(extracted); toast.success("Copied to clipboard"); }}
                  className="inline-flex items-center gap-1 text-xs font-mono text-[#C5C0CA] hover:text-[#F6F3EF]"
                >
                  <Copy size={12} /> Copy
                </button>
                <button
                  type="button"
                  onClick={() => {
                    const stem = file?.name.replace(/\.[^.]+$/, "") || "ocr";
                    triggerBlobDownload(new Blob([extracted], { type: "text/plain" }), `${stem}_ocr.txt`);
                  }}
                  className="inline-flex items-center gap-1 text-xs font-mono text-[#D3BEF5] hover:underline"
                >
                  <Download size={12} /> .TXT
                </button>
                <button
                  type="button"
                  onClick={exportDoc}
                  className="inline-flex items-center gap-1 text-xs font-mono text-[#D3BEF5] hover:underline"
                >
                  <Download size={12} /> .DOC
                </button>
              </div>
            )}
          </div>

          <textarea
            value={extracted}
            onChange={(e) => setExtracted(e.target.value)}
            placeholder="Recognized text will appear here..."
            rows={15}
            className="flex-1 w-full bg-[#09090B] border border-[#37333E] focus:border-[#B9A0E6] rounded-xl p-3 font-mono text-xs text-[#F6F3EF] outline-none"
          />
        </Card>
      </div>
    </div>
  );
}
