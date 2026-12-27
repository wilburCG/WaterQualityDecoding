"use client";

import { useEffect, useRef, useState } from "react";
import { loadAMap } from "@/lib/amap";

/**
 * 报告解码页的点位点选器（高德官方 JS API）。
 * 点击地图回填 GCJ-02 经纬度；手输坐标时标记同步移动。全链路 GCJ-02。
 */
export default function LocationPicker({
  lng,
  lat,
  onPick,
}: {
  lng: string;
  lat: string;
  onPick: (lng: string, lat: string) => void;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<any>(null);
  const markerRef = useRef<any>(null);
  const AMapRef = useRef<any>(null);
  const onPickRef = useRef(onPick);
  onPickRef.current = onPick;
  const [failed, setFailed] = useState<string | null>(null);

  const lngNum = Number(lng);
  const latNum = Number(lat);
  const valid =
    lng.trim() !== "" &&
    lat.trim() !== "" &&
    Number.isFinite(lngNum) &&
    Number.isFinite(latNum) &&
    lngNum >= 72 &&
    lngNum <= 138 &&
    latNum >= 0 &&
    latNum <= 56;

  // 初始化（只一次）
  useEffect(() => {
    let alive = true;
    loadAMap()
      .then((AMap) => {
        if (!alive || !containerRef.current || mapRef.current) return;
        AMapRef.current = AMap;
        const initialCenter: [number, number] = [121.52, 31.15];
        const map = new AMap.Map(containerRef.current, {
          zoom: 14,
          center: initialCenter,
          viewMode: "2D",
        });
        map.on("click", (e: any) => {
          onPickRef.current(e.lnglat.getLng().toFixed(6), e.lnglat.getLat().toFixed(6));
        });
        mapRef.current = map;
      })
      .catch((e) => alive && setFailed(e.message || "地图加载失败"));
    return () => {
      alive = false;
    };
  }, []);

  // 外部（点选或手输）坐标变化 → 更新标记并居中
  useEffect(() => {
    const map = mapRef.current;
    const AMap = AMapRef.current;
    if (!map || !AMap) return;
    if (valid) {
      const pos: [number, number] = [lngNum, latNum];
      if (markerRef.current) {
        markerRef.current.setPosition(pos);
      } else {
        markerRef.current = new AMap.Marker({ position: pos });
        map.add(markerRef.current);
      }
    } else if (markerRef.current) {
      map.remove(markerRef.current);
      markerRef.current = null;
    }
  }, [valid, lngNum, latNum]);

  return (
    <div className="mt-2">
      <div
        ref={containerRef}
        className="relative h-56 w-full overflow-hidden rounded-lg border border-slate-300"
      >
        {failed && (
          <div className="absolute inset-0 flex items-center justify-center bg-slate-50 text-xs text-slate-400">
            地图加载失败：{failed}
          </div>
        )}
      </div>
      <p className="mt-1 text-xs text-slate-400">
        点击地图自动填入坐标（高德 GCJ-02，与底图一致；也可直接粘贴高德地图查到的经纬度）
      </p>
    </div>
  );
}
