export default function Page() {
  return (
    <main style={{ color: "var(--never-defined-anywhere)" }}>
      <h2>No h1 on this page</h2>
      <img src="/hero.png" ref={(el) => { if (el) el.dataset.ready = "1"; }} />
      <form>
        <input name="email" type="email" autoComplete="off" />
        <select name="topic"><option>Sales</option></select>
        <button type="submit">Send</button>
      </form>
      <style>{`  .w0 { width: 100px; font-size: 13px; color: #003456; }
  .w1 { width: 107px; font-size: 14px; color: #013456; }
  .w2 { width: 114px; font-size: 15px; color: #023456; }
  .w3 { width: 121px; font-size: 16px; color: #033456; }
  .w4 { width: 128px; font-size: 17px; color: #043456; }
  .w5 { width: 135px; font-size: 18px; color: #053456; }
  .w6 { width: 142px; font-size: 19px; color: #063456; }
  .w7 { width: 149px; font-size: 20px; color: #073456; }
  .w8 { width: 156px; font-size: 21px; color: #083456; }
  .w9 { width: 163px; font-size: 22px; color: #093456; }
  .w10 { width: 170px; font-size: 23px; color: #0a3456; }
  .w11 { width: 177px; font-size: 24px; color: #0b3456; }`}</style>
    </main>
  );
}
