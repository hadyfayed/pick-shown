import "./mobile-app-home.css";

export function MobileAppHome() {
  return (
    <div className="mobile-app-home">
      <p className="time">9:41</p>
      <div className="signal"></div>
      <div className="wifi"></div>
      <div className="battery"></div>
      <div className="avatar">
        <div className="avatar-bg"></div>
        <p className="initial">H</p>
        <div className="avatar-rule"></div>
      </div>
      <p className="greeting">Good evening</p>
      <p className="name">hady</p>
      <div className="bell">
        <div className="bell-bg"></div>
        <div className="bell-dome"></div>
        <div className="bell-skirt"></div>
        <div className="bell-clapper"></div>
        <div className="bell-dot"></div>
      </div>
      <div className="balance-panel">
        <p className="label">Total balance · USD</p>
        <p className="amount">$24,806.42</p>
        <div className="brass-rule"></div>
        <div className="accounts">
          <div className="acct-sar">
            <p className="code">SAR</p>
            <p className="amt">62,400.00</p>
          </div>
          <div className="acct-aed">
            <p className="code-2">AED</p>
            <p className="amt-2">18,250.00</p>
          </div>
          <div className="acct-usd">
            <p className="code-3">USD</p>
            <p className="amt-3">3,196.42</p>
          </div>
        </div>
      </div>
      <div className="send-money">
        <div className="send-money-bg"></div>
        <p className="send-money-label">Send money</p>
      </div>
      <div className="secondary-actions">
        <div className="bg"></div>
        <p className="request">↓  Request</p>
        <div className="div1"></div>
        <p className="exchange">⇄  Exchange</p>
        <div className="div2"></div>
        <p className="topup">+  Top up</p>
      </div>
      <p className="activity-title">Recent activity</p>
      <p className="see-all">See all</p>
      <div className="activity">
        <div className="bg-2"></div>
        <div className="txn-salary">
          <div className="icon"></div>
          <p className="glyph">$</p>
          <p className="title">Salary</p>
          <p className="sub">Acme Studio · Today</p>
          <p className="amount-2">+$4,200.00</p>
          <div className="divider"></div>
        </div>
        <div className="txn-groceries">
          <div className="icon-2"></div>
          <p className="glyph-2">G</p>
          <p className="title-2">Groceries</p>
          <p className="sub-2">Market Basket · Yesterday</p>
          <p className="amount-3">-$86.40</p>
          <div className="divider-2"></div>
        </div>
        <div className="txn-flight">
          <div className="icon-3"></div>
          <p className="glyph-3">✈</p>
          <p className="title-3">Flight</p>
          <p className="sub-3">Riyadh → Dubai · Mon</p>
          <p className="amount-4">-$312.00</p>
        </div>
      </div>
      <p className="goal-label">Dubai trip goal · $2,040 of $3,000 saved (68%)</p>
      <div className="goal-bar">
        <div className="track"></div>
        <div className="bar"></div>
      </div>
      <div className="goal"></div>
      <div className="bottom-nav">
        <div className="nav-line"></div>
        <div className="nav-indicator"></div>
        <p className="nav-home">Home</p>
        <p className="nav-cards">Cards</p>
        <p className="nav-goals">Goals</p>
        <p className="nav-profile">Profile</p>
        <div className="home-indicator"></div>
      </div>
    </div>
  );
}

/* mobile-app-home.css */
.mobile-app-home {
  position: relative;
  width: 390px;
  height: 844px;
  border-radius: 44px;
  background: #F6F7F4;
}
.time {
  position: absolute;
  left: 32px;
  top: 22px;
  width: 80px;
  color: #14201B;
  font-family: "Inter";
  font-size: 15px;
  font-weight: 600;
  line-height: 20px;
}
.signal {
  position: absolute;
  left: 292px;
  top: 28px;
  width: 18px;
  height: 10px;
  border-radius: 3px;
  background: #14201B;
}
.wifi {
  position: absolute;
  left: 316px;
  top: 28px;
  width: 16px;
  height: 10px;
  border-radius: 3px;
  background: #14201B;
}
.battery {
  position: absolute;
  left: 338px;
  top: 27px;
  width: 25px;
  height: 12px;
  border-radius: 4px;
  background: #14201B;
}
.avatar {
  position: absolute;
  left: 24px;
  top: 56px;
  width: 52px;
  height: 52px;
  border-radius: 12px;
  background: rgba(0, 0, 0, 0.00);
}
.avatar-bg {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 52px;
  height: 52px;
  border-radius: 12px;
  background: #0B3D2E;
}
.initial {
  position: absolute;
  left: 0px;
  top: 11px;
  width: 52px;
  color: #FFFFFF;
  font-family: "Inter";
  font-size: 22px;
  font-weight: 700;
  line-height: 30px;
  text-align: center;
}
.avatar-rule {
  position: absolute;
  left: 14px;
  top: 40px;
  width: 24px;
  height: 3px;
  border-radius: 1px;
  background: #D9A441;
}
.greeting {
  position: absolute;
  left: 90px;
  top: 58px;
  width: 210px;
  color: #4C5A54;
  font-family: "Inter";
  font-size: 14px;
  font-weight: 400;
  line-height: 19px;
}
.name {
  position: absolute;
  left: 90px;
  top: 78px;
  width: 210px;
  color: #14201B;
  font-family: "Inter";
  font-size: 20px;
  font-weight: 700;
  line-height: 27px;
}
.bell {
  position: absolute;
  left: 314px;
  top: 56px;
  width: 52px;
  height: 52px;
  border-radius: 26px;
  background: rgba(0, 0, 0, 0.00);
}
.bell-bg {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: #FFFFFF;
  border: 1.5px solid #DCE3DD;
}
.bell-dome {
  position: absolute;
  left: 17px;
  top: 14px;
  width: 18px;
  height: 20px;
  border-radius: 50%;
  background: #14201B;
}
.bell-skirt {
  position: absolute;
  left: 14px;
  top: 30px;
  width: 24px;
  height: 5px;
  border-radius: 2px;
  background: #14201B;
}
.bell-clapper {
  position: absolute;
  left: 23px;
  top: 38px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #14201B;
}
.bell-dot {
  position: absolute;
  left: 34px;
  top: 12px;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #D9A441;
}
.balance-panel {
  position: absolute;
  left: 24px;
  top: 128px;
  width: 342px;
  height: 188px;
  border-radius: 16px;
  background: #0B3D2E;
}
.label {
  position: absolute;
  left: 24px;
  top: 20px;
  width: 260px;
  color: #B9D2C4;
  font-family: "Inter";
  font-size: 14px;
  font-weight: 600;
  line-height: 19px;
}
.amount {
  position: absolute;
  left: 24px;
  top: 42px;
  width: 300px;
  color: #FFFFFF;
  font-family: "Inter";
  font-size: 40px;
  font-weight: 700;
  line-height: 54px;
  letter-spacing: -0.5px;
}
.brass-rule {
  position: absolute;
  left: 24px;
  top: 100px;
  width: 48px;
  height: 3px;
  border-radius: 1px;
  background: #D9A441;
}
.accounts {
  position: absolute;
  left: 24px;
  top: 118px;
  width: 300px;
  height: 48px;
  background: rgba(0, 0, 0, 0.00);
}
.acct-sar {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 100px;
  height: 44px;
  background: rgba(0, 0, 0, 0.00);
}
.code {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 100px;
  color: #E8C87A;
  font-family: "Inter";
  font-size: 13px;
  font-weight: 700;
  line-height: 18px;
}
.amt {
  position: absolute;
  left: 0px;
  top: 20px;
  width: 100px;
  color: #FFFFFF;
  font-family: "Inter";
  font-size: 15px;
  font-weight: 600;
  line-height: 20px;
}
.acct-aed {
  position: absolute;
  left: 106px;
  top: 0px;
  width: 100px;
  height: 44px;
  background: rgba(0, 0, 0, 0.00);
}
.code-2 {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 100px;
  color: #E8C87A;
  font-family: "Inter";
  font-size: 13px;
  font-weight: 700;
  line-height: 18px;
}
.amt-2 {
  position: absolute;
  left: 0px;
  top: 20px;
  width: 100px;
  color: #FFFFFF;
  font-family: "Inter";
  font-size: 15px;
  font-weight: 600;
  line-height: 20px;
}
.acct-usd {
  position: absolute;
  left: 212px;
  top: 0px;
  width: 100px;
  height: 44px;
  background: rgba(0, 0, 0, 0.00);
}
.code-3 {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 100px;
  color: #E8C87A;
  font-family: "Inter";
  font-size: 13px;
  font-weight: 700;
  line-height: 18px;
}
.amt-3 {
  position: absolute;
  left: 0px;
  top: 20px;
  width: 100px;
  color: #FFFFFF;
  font-family: "Inter";
  font-size: 15px;
  font-weight: 600;
  line-height: 20px;
}
.send-money {
  position: absolute;
  left: 24px;
  top: 332px;
  width: 342px;
  height: 54px;
  border-radius: 12px;
  background: rgba(0, 0, 0, 0.00);
}
.send-money-bg {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 342px;
  height: 54px;
  border-radius: 12px;
  background: #D9A441;
}
.send-money-label {
  position: absolute;
  left: 0px;
  top: 16.52px;
  width: 342px;
  color: #14201B;
  font-family: "Inter";
  font-size: 17px;
  font-weight: 600;
  line-height: 23px;
  text-align: center;
}
.secondary-actions {
  position: absolute;
  left: 24px;
  top: 402px;
  width: 342px;
  height: 58px;
  border-radius: 12px;
  background: #FFFFFF;
}
.bg {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 342px;
  height: 58px;
  border-radius: 12px;
  background: #FFFFFF;
  border: 1.5px solid #DCE3DD;
}
.request {
  position: absolute;
  left: 0px;
  top: 17px;
  width: 114px;
  color: #14201B;
  font-family: "Inter";
  font-size: 15px;
  font-weight: 600;
  line-height: 20px;
  text-align: center;
}
.div1 {
  position: absolute;
  left: 114px;
  top: 14px;
  width: 1px;
  height: 30px;
  background: #DCE3DD;
}
.exchange {
  position: absolute;
  left: 114px;
  top: 17px;
  width: 114px;
  color: #14201B;
  font-family: "Inter";
  font-size: 15px;
  font-weight: 600;
  line-height: 20px;
  text-align: center;
}
.div2 {
  position: absolute;
  left: 228px;
  top: 14px;
  width: 1px;
  height: 30px;
  background: #DCE3DD;
}
.topup {
  position: absolute;
  left: 228px;
  top: 17px;
  width: 114px;
  color: #14201B;
  font-family: "Inter";
  font-size: 15px;
  font-weight: 600;
  line-height: 20px;
  text-align: center;
}
.activity-title {
  position: absolute;
  left: 24px;
  top: 488px;
  width: 220px;
  color: #14201B;
  font-family: "Inter";
  font-size: 17px;
  font-weight: 700;
  line-height: 23px;
}
.see-all {
  position: absolute;
  left: 266px;
  top: 490px;
  width: 100px;
  color: #8A5A00;
  font-family: "Inter";
  font-size: 14px;
  font-weight: 600;
  line-height: 19px;
  text-align: right;
}
.activity {
  position: absolute;
  left: 24px;
  top: 516px;
  width: 342px;
  height: 204px;
  border-radius: 16px;
  background: #FFFFFF;
}
.bg-2 {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 342px;
  height: 204px;
  border-radius: 16px;
  background: #FFFFFF;
  border: 1.5px solid #DCE3DD;
}
.txn-salary {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 342px;
  height: 72px;
  background: rgba(0, 0, 0, 0.00);
}
.icon {
  position: absolute;
  left: 16px;
  top: 14px;
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: #E3EFE8;
}
.glyph {
  position: absolute;
  left: 16px;
  top: 24px;
  width: 44px;
  color: #0B3D2E;
  font-family: "Inter";
  font-size: 17px;
  font-weight: 700;
  line-height: 23px;
  text-align: center;
}
.title {
  position: absolute;
  left: 76px;
  top: 14px;
  width: 170px;
  color: #14201B;
  font-family: "Inter";
  font-size: 16px;
  font-weight: 600;
  line-height: 22px;
}
.sub {
  position: absolute;
  left: 76px;
  top: 38px;
  width: 190px;
  color: #4C5A54;
  font-family: "Inter";
  font-size: 13px;
  font-weight: 400;
  line-height: 18px;
}
.amount-2 {
  position: absolute;
  left: 232px;
  top: 24px;
  width: 94px;
  color: #0E7A4F;
  font-family: "Inter";
  font-size: 15px;
  font-weight: 700;
  line-height: 20px;
  text-align: right;
}
.divider {
  position: absolute;
  left: 76px;
  top: 71px;
  width: 266px;
  height: 1px;
  background: #DCE3DD;
}
.txn-groceries {
  position: absolute;
  left: 0px;
  top: 68px;
  width: 342px;
  height: 72px;
  background: rgba(0, 0, 0, 0.00);
}
.icon-2 {
  position: absolute;
  left: 16px;
  top: 14px;
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: #E3EFE8;
}
.glyph-2 {
  position: absolute;
  left: 16px;
  top: 24px;
  width: 44px;
  color: #0B3D2E;
  font-family: "Inter";
  font-size: 17px;
  font-weight: 700;
  line-height: 23px;
  text-align: center;
}
.title-2 {
  position: absolute;
  left: 76px;
  top: 14px;
  width: 170px;
  color: #14201B;
  font-family: "Inter";
  font-size: 16px;
  font-weight: 600;
  line-height: 22px;
}
.sub-2 {
  position: absolute;
  left: 76px;
  top: 38px;
  width: 190px;
  color: #4C5A54;
  font-family: "Inter";
  font-size: 13px;
  font-weight: 400;
  line-height: 18px;
}
.amount-3 {
  position: absolute;
  left: 232px;
  top: 24px;
  width: 94px;
  color: #14201B;
  font-family: "Inter";
  font-size: 15px;
  font-weight: 700;
  line-height: 20px;
  text-align: right;
}
.divider-2 {
  position: absolute;
  left: 76px;
  top: 71px;
  width: 266px;
  height: 1px;
  background: #DCE3DD;
}
.txn-flight {
  position: absolute;
  left: 0px;
  top: 136px;
  width: 342px;
  height: 72px;
  background: rgba(0, 0, 0, 0.00);
}
.icon-3 {
  position: absolute;
  left: 16px;
  top: 14px;
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: #E3EFE8;
}
.glyph-3 {
  position: absolute;
  left: 16px;
  top: 24px;
  width: 44px;
  color: #0B3D2E;
  font-family: "Inter";
  font-size: 17px;
  font-weight: 700;
  line-height: 23px;
  text-align: center;
}
.title-3 {
  position: absolute;
  left: 76px;
  top: 14px;
  width: 170px;
  color: #14201B;
  font-family: "Inter";
  font-size: 16px;
  font-weight: 600;
  line-height: 22px;
}
.sub-3 {
  position: absolute;
  left: 76px;
  top: 38px;
  width: 190px;
  color: #4C5A54;
  font-family: "Inter";
  font-size: 13px;
  font-weight: 400;
  line-height: 18px;
}
.amount-4 {
  position: absolute;
  left: 232px;
  top: 24px;
  width: 94px;
  color: #14201B;
  font-family: "Inter";
  font-size: 15px;
  font-weight: 700;
  line-height: 20px;
  text-align: right;
}
.goal-label {
  position: absolute;
  left: 24px;
  top: 728px;
  width: 342px;
  color: #0B3D2E;
  font-family: "Inter";
  font-size: 13px;
  font-weight: 600;
  line-height: 18px;
}
.goal-bar {
  position: absolute;
  left: 24px;
  top: 750px;
  width: 342px;
  height: 6px;
  background: rgba(0, 0, 0, 0.00);
}
.track {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 342px;
  height: 6px;
  border-radius: 3px;
  background: #DCE3DD;
}
.bar {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 233px;
  height: 6px;
  border-radius: 3px;
  background: #0E7A4F;
}
.goal {
  position: absolute;
  left: 24px;
  top: 752px;
  width: 342px;
  height: 0px;
  background: rgba(0, 0, 0, 0.00);
}
.bottom-nav {
  position: absolute;
  left: 0px;
  top: 764px;
  width: 390px;
  height: 80px;
  background: #FFFFFF;
}
.nav-line {
  position: absolute;
  left: 0px;
  top: 0px;
  width: 390px;
  height: 1px;
  background: #DCE3DD;
}
.nav-indicator {
  position: absolute;
  left: 40px;
  top: 0px;
  width: 48px;
  height: 3px;
  border-radius: 1px;
  background: #D9A441;
}
.nav-home {
  position: absolute;
  left: 24px;
  top: 16px;
  width: 80px;
  color: #0B3D2E;
  font-family: "Inter";
  font-size: 14px;
  font-weight: 700;
  line-height: 19px;
  text-align: center;
}
.nav-cards {
  position: absolute;
  left: 110px;
  top: 16px;
  width: 80px;
  color: #4C5A54;
  font-family: "Inter";
  font-size: 14px;
  font-weight: 500;
  line-height: 19px;
  text-align: center;
}
.nav-goals {
  position: absolute;
  left: 196px;
  top: 16px;
  width: 80px;
  color: #4C5A54;
  font-family: "Inter";
  font-size: 14px;
  font-weight: 500;
  line-height: 19px;
  text-align: center;
}
.nav-profile {
  position: absolute;
  left: 282px;
  top: 16px;
  width: 80px;
  color: #4C5A54;
  font-family: "Inter";
  font-size: 14px;
  font-weight: 500;
  line-height: 19px;
  text-align: center;
}
.home-indicator {
  position: absolute;
  left: 145px;
  top: 58px;
  width: 100px;
  height: 5px;
  border-radius: 3px;
  background: #14201B;
}
