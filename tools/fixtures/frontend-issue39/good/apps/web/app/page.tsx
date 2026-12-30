import { Inter } from "next/font/google";
import { Header } from "../components/Header";
import styles from "./page.module.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export default function Page() {
  return (
    <main className={`${inter.variable} ${styles.page}`}>
      <Header />
      <h1>Book a table</h1>
      <img src="/room.jpg" ref={(el) => { if (el) el.dataset.ready = "1"; }} alt="" />
      {/* The native <select> styling lives in @fixture/ui. */}
      <form>
        <label htmlFor="email">Email</label>
        <input id="email" name="email" type="email" autoComplete="email" />
        <input name="company" type="text" tabIndex={-1} aria-hidden="true" autoComplete="off" />
        <button type="submit">Book</button>
      </form>
    </main>
  );
}
