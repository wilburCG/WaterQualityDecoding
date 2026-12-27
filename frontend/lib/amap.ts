/**
 * 高德地图 JS API 加载器（单例）。
 *
 * - 使用 JS API 1.4.15：仅需 Web 端 Key（无需 2.0 的安全密钥 securityJsCode）。
 * - Key 在构建期通过 NEXT_PUBLIC_AMAP_KEY 注入（见 Dockerfile / docker-compose）。
 * - 坐标系：高德底图为 GCJ-02，本应用库内坐标同样是 GCJ-02，直接传入即可。
 */

const AMAP_KEY = process.env.NEXT_PUBLIC_AMAP_KEY || "";
const AMAP_VERSION = "1.4.15";

declare global {
  interface Window {
    AMap?: any;
    __amapReady?: () => void;
  }
}

let loader: Promise<any> | null = null;

export function loadAMap(): Promise<any> {
  if (typeof window === "undefined") {
    return Promise.reject(new Error("AMap 只能在浏览器环境加载"));
  }
  if (window.AMap) return Promise.resolve(window.AMap);
  if (loader) return loader;

  loader = new Promise((resolve, reject) => {
    if (!AMAP_KEY) {
      reject(new Error("缺少 NEXT_PUBLIC_AMAP_KEY"));
      return;
    }
    window.__amapReady = () => {
      if (window.AMap) resolve(window.AMap);
      else reject(new Error("高德地图脚本加载异常"));
    };
    const script = document.createElement("script");
    script.src = `https://webapi.amap.com/maps?v=${AMAP_VERSION}&key=${AMAP_KEY}&callback=__amapReady`;
    script.async = true;
    script.onerror = () => reject(new Error("高德地图脚本加载失败（网络问题？）"));
    document.head.appendChild(script);
  });

  return loader;
}
