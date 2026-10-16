"use client";

import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

/**
 * 报告解码页的点位点选器。
 * 底图为高德栅格瓦片（GCJ-02，免 Key），点击地图回填经纬度；
 * 手工修改经纬度输入框时标记同步移动。全链路坐标均为 GCJ-02。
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
  const mapRef = useRef<L.Map | null>(null);
  const markerRef = useRef<L.Marker | null>(null);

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
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, {
      zoomControl: true,
      attributionControl: true,
    }).setView([31.15, 121.52], 14);

    L.tileLayer(
      "https://webrd{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}",
      {
        subdomains: ["01", "02", "03", "04"],
        maxZoom: 18,
        attribution: "&copy; 高德地图",
      },
    ).addTo(map);

    map.on("click", (e: L.LeafletMouseEvent) => {
      onPick(e.latlng.lng.toFixed(6), e.latlng.lat.toFixed(6));
    });

    mapRef.current = map;
    setTimeout(() => map.invalidateSize(), 200);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 外部（点选或手输）坐标变化 → 更新标记
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (valid) {
      const pos = L.latLng(latNum, lngNum);
      if (markerRef.current) {
        markerRef.current.setLatLng(pos);
      } else {
        markerRef.current = L.marker(pos).addTo(map);
      }
    } else if (markerRef.current) {
      map.removeLayer(markerRef.current);
      markerRef.current = null;
    }
  }, [valid, lngNum, latNum]);

  return (
    <div className="mt-2">
      <div
        ref={containerRef}
        className="h-56 w-full overflow-hidden rounded-lg border border-slate-300"
      />
      <p className="mt-1 text-xs text-slate-400">
        点击地图自动填入坐标（高德 GCJ-02 坐标系，与底图一致；也可直接在上方粘贴高德地图查到的经纬度）
      </p>
    </div>
  );
}
