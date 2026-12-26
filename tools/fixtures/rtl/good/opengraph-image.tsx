import { ImageResponse } from "@vercel/og";
export default function Image() {
  return new ImageResponse(<div className="ml-10 text-left" style={{ left: 40 }}>Pick Shown</div>);
}
