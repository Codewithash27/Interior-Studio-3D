import "./globals.css";

export const metadata = {
  title: "Interior 3D Studio",
  description: "Upload your drawings and get a 3D design back.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
