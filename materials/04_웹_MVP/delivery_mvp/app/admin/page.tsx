"use client";

import "./admin.css";
import "./feedback-admin.css";
import "./interest-admin.css";
import { useEffect, useState } from "react";

type Interest = {
  type: "preorder_submitted" | "launch_interest_declined";
  instagram?: string;
  createdAt: string;
};

export default function Admin() {
  const [interest, setInterest] = useState<Interest[]>([]);

  useEffect(() => {
    const load = () => fetch("/api/events").then((response) => response.json()).then((data) => setInterest(data.interest || [])).catch(() => {});
    load();
    const timer = setInterval(load, 10000);
    return () => clearInterval(timer);
  }, []);

  const preorders = interest.filter((item) => item.type === "preorder_submitted");
  const declined = interest.filter((item) => item.type === "launch_interest_declined");

  return (
    <main className="admin">
      <header>
        <div><span className="brand">채움</span><b>출시 관심 응답</b></div>
        <a href="/">서비스 보기 ↗</a>
      </header>
      <section className="admin-body">
        <div className="dash-title">
          <div><p>사전예약 현황</p><h1>출시 관심 응답</h1></div>
          <span>● 실시간 · 10초마다 갱신</span>
        </div>
        <section className="feedback-list">
          <h2>전체 응답 <span>사전예약 {preorders.length}명 · 관심 없음 {declined.length}명</span></h2>
          {interest.length ? interest.map((item, index) => (
            <article key={index}>
              <b className={item.type === "preorder_submitted" ? "reserved" : "declined"}>{item.type === "preorder_submitted" ? "사전예약" : "관심 없음"}</b>
              <p>{item.instagram ? `@${item.instagram}` : "—"}</p>
              <time>{new Date(item.createdAt + "Z").toLocaleString("ko-KR")}</time>
            </article>
          )) : <p className="no-data">아직 출시 관심 응답이 없습니다.</p>}
        </section>
      </section>
    </main>
  );
}
