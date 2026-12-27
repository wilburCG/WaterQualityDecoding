"use client";

import { useEffect, useRef, useState } from "react";
import { loadAMap } from "@/lib/amap";

export type SiteGroup = {
  key: string;
  name: string;
  river: string;
  lng: number;
  lat: number;
  latestGrade: number;
  samples: { id: number; sampledAt: string; grade: number | null }[];
};

const GRADE_HEX: Record<number, string> = {
  1: "#2563eb",
  2: "#0891b2",
  3: "#16a34a",
  4: "#ca8a04",
  5: "#ea580c",
  6: "#dc2626",
};

const GRADE_LABEL = ["", "Ⅰ", "Ⅱ", "Ⅲ", "Ⅳ", "Ⅴ", "劣Ⅴ"];

const DEFAULT_CENTER: [number, number] = [121.52, 31.15];

/**
 * 河流地图主视图（高德官方 JS API）。
 * 库内坐标一律 GCJ-02，与高德底图同坐标系，直接上图。
 */
export default function AMapView({
  groups,
  focus,
}: {
  groups: SiteGroup[];
  focus: SiteGroup | null;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<any>(null);
  const AMapRef = useRef<any>(null);
  const infoRef = useRef<any>(null);
  const markersRef = useRef<any[]>([]);
  const satRef = useRef<any>(null);
  const roadRef = useRef<any>(null);
  const [satellite, setSatellite] = useState(false);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);

  // 初始化地图（只一次）
  useEffect(() => {
    let alive = true;
    loadAMap()
      .then((AMap) => {
        if (!alive || !containerRef.current || mapRef.current) return;
        AMapRef.current = AMap;
        const map = new AMap.Map(containerRef.current, {
          zoom: 13,
          center: DEFAULT_CENTER,
          viewMode: "2D",
        });
        mapRef.current = map;
        infoRef.current = new AMap.InfoWindow({ offset: new AMap.Pixel(0, -12) });

        // 卫星影像 + 路网注记（默认隐藏，按钮切换）
        const sat = new AMap.TileLayer.Satellite({ zIndex: 2 });
        const road = new AMap.TileLayer.RoadNet({ zIndex: 3 });
        map.add([sat, road]);
        sat.hide();
        road.hide();
        satRef.current = sat;
        roadRef.current = road;
        setReady(true);
      })
      .catch((e) => alive && setFailed(e.message || "地图加载失败"));
    return () => {
      alive = false;
    };
  }, []);

  // 绘制点位
  useEffect(() => {
    const map = mapRef.current;
    const AMap = AMapRef.current;
    if (!map || !AMap) return;

    if (markersRef.current.length) {
      map.remove(markersRef.current);
      markersRef.current = [];
    }

    const markers = groups.map((g) => {
      const color = GRADE_HEX[g.latestGrade] ?? "#94a3b8";
      const marker = new AMap.CircleMarker({
        center: [g.lng, g.lat],
        radius: 9,
        strokeColor: "#ffffff",
        strokeWeight: 2,
        fillColor: color,
        fillOpacity: 0.95,
        zIndex: 20,
        cursor: "pointer",
        bubble: false,
      });

      const rows = g.samples
        .map((s) => {
          const label = s.grade ? GRADE_LABEL[s.grade] : "-";
          return `${new Date(s.sampledAt).toLocaleDateString("zh-CN")}：${label} 类`;
        })
        .join("<br/>");

      marker.on("click", () => {
        infoRef.current.setContent(
          `<div style="min-width:150px">
             <b>${g.river ? g.river + " · " : ""}${g.name}</b><br/>
             <span style="color:#64748b;font-size:12px">${g.samples.length} 次分享</span><br/>
             <span style="font-size:12px;line-height:1.7">${rows}</span>
           </div>`,
        );
        infoRef.current.open(map, [g.lng, g.lat]);
      });
      return marker;
    });

    markersRef.current = markers;
    map.add(markers);

    if (markers.length) {
      map.setFitView(markers, false, [70, 70, 70, 70], 15);
    }
  }, [groups, ready]);

  // 侧边栏聚焦
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !focus) return;
    if (infoRef.current) infoRef.current.close();
    // setZoomAndCenter(zoom, center, immediately, duration)
    map.setZoomAndCenter(16, [focus.lng, focus.lat], false, 400);
  }, [focus, ready]);

  // 卫星/矢量切换
  useEffect(() => {
    const sat = satRef.current;
    const road = roadRef.current;
    if (!sat || !road) return;
    if (satellite) {
      sat.show();
      road.show();
    } else {
      sat.hide();
      road.hide();
    }
  }, [satellite]);

  return (
    <div className="relative h-full min-h-[420px] w-full overflow-hidden rounded-2xl border border-slate-200">
      <div ref={containerRef} className="h-full w-full" />
      <div className="absolute right-3 top-3 z-[1000] flex overflow-hidden rounded-lg border border-slate-300 bg-white text-xs shadow-sm">
        <button
          onClick={() => setSatellite(false)}
          className={`px-3 py-1.5 ${!satellite ? "bg-brand text-white" : "text-slate-600"}`}
        >
          矢量地图
        </button>
        <button
          onClick={() => setSatellite(true)}
          className={`px-3 py-1.5 ${satellite ? "bg-brand text-white" : "text-slate-600"}`}
        >
          卫星影像
        </button>
      </div>
      {failed && (
        <div className="absolute inset-0 flex items-center justify-center bg-slate-50 text-sm text-slate-400">
          地图加载失败：{failed}
        </div>
      )}
    </div>
  );
}
