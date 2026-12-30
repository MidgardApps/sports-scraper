import { useEffect, useState } from "react";

// The quiet zone that the standard asks for around the picture.
const BORDER = 4;

/** Return the drawing of the dark squares, one row after the other. */
async function draw(text: string): Promise<{ size: number; path: string }> {
  const { encodeQR } = await import("qr");
  const rows = encodeQR(text, "raw", { border: BORDER });
  const path = rows
    .flatMap((row, y) => row.map((dark, x) => (dark ? `M${x} ${y}h1v1h-1z` : "")))
    .join("");
  return { size: rows.length, path };
}

/** A QR code. It stays dark on white in the dark theme too, because many cameras need that. */
export function QrCode({ text, label }: { text: string; label: string }) {
  const [drawing, setDrawing] = useState<Awaited<ReturnType<typeof draw>> | null>(null);
  useEffect(() => {
    let current = true;
    // Without the picture there is still the key as text, so a failure to load it needs no message.
    draw(text).then(
      (made) => current && setDrawing(made),
      () => undefined,
    );
    return () => {
      current = false;
    };
  }, [text]);
  return drawing ? (
    <svg
      role="img"
      aria-label={label}
      viewBox={`0 0 ${drawing.size} ${drawing.size}`}
      shapeRendering="crispEdges"
      className="size-52 rounded-lg border border-line"
    >
      <rect width="100%" height="100%" fill="#fff" />
      <path d={drawing.path} fill="#000" />
    </svg>
  ) : null;
}
