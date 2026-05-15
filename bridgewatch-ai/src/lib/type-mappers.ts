/**
 * Type mappers: converts backend API values into frontend display records.
 */

import type { EventRecord, ObjectType, ReviewStatus, RiskLevel, SceneType } from "../types";
import type { EventApiItem, MonitoringPoint } from "./api";

export function mapRiskLevel(level: string): RiskLevel {
  const mapping: Record<string, RiskLevel> = {
    high: "高",
    medium: "中",
    low: "低",
  };
  return mapping[level] ?? "中";
}

export function mapSceneType(scene: string | null): SceneType {
  const mapping: Record<string, SceneType> = {
    day: "白天",
    night: "夜间",
    rain_fog: "雨雾",
  };
  return mapping[scene ?? ""] ?? "白天";
}

export function mapReviewStatus(status: string): ReviewStatus {
  const mapping: Record<string, ReviewStatus> = {
    pending: "待复核",
    reviewed: "已确认",
  };
  return mapping[status] ?? "待复核";
}

export function mapObjectType(type: string): string {
  const mapping: Record<string, string> = {
    bridge: "桥梁",
    tunnel: "隧道",
  };
  return mapping[type] ?? type;
}

function formatSeconds(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export function formatClipRange(start: number, end: number): string {
  return `${formatSeconds(start)} - ${formatSeconds(end)}`;
}

function inferObjectType(api: EventApiItem): ObjectType {
  if (api.event_type === "smoke" || api.event_type === "stopped_vehicle") return "隧道";
  if (api.event_type === "ship_collision") return "长大桥梁";
  return "普通桥梁";
}

function eventTitle(eventType: string): string {
  const labels: Record<string, string> = {
    collapse: "桥体坍塌风险",
    deformation: "桥面变形异常",
    congestion: "车辆积压",
    fire: "桥面火情",
    ship_collision: "船舶碰撞风险",
    smoke: "隧道烟雾异常",
    stopped_vehicle: "异常停车",
  };
  return labels[eventType] ?? eventType;
}

function eventOverlay(eventType: string) {
  const labels: Record<string, string> = {
    collapse: "桥面异常",
    deformation: "变形段",
    congestion: "拥堵区域",
    fire: "火点区域",
    ship_collision: "目标船舶",
    smoke: "烟雾区域",
    stopped_vehicle: "停车目标",
  };

  return [
    {
      id: `${eventType}-overlay`,
      label: labels[eventType] ?? "风险区域",
      left: eventType === "ship_collision" ? 24 : 38,
      top: eventType === "smoke" ? 34 : 44,
      width: eventType === "congestion" ? 42 : 24,
      height: eventType === "fire" ? 20 : 15,
    },
  ];
}

export function mapEventApiToRecord(api: EventApiItem): EventRecord {
  return {
    id: api.event_id,
    videoId: api.video_id,
    objectName: api.object_name ?? api.object_id,
    objectType: inferObjectType(api),
    type: api.event_type,
    title: eventTitle(api.event_type),
    riskLevel: mapRiskLevel(api.risk_level),
    scene: mapSceneType(api.scene_type),
    time: api.event_time,
    camera: api.video_name ?? api.video_id,
    confidence: api.risk_level === "high" ? 98 : api.risk_level === "medium" ? 88 : 76,
    clipRange: formatClipRange(api.start_second, api.end_second),
    sensorSignal: api.result_desc ?? "",
    status: mapReviewStatus(api.review_status),
    description: api.result_desc ?? "",
    overlays: eventOverlay(api.event_type),
  };
}

export function mapEventsApiToRecords(apiEvents: EventApiItem[]): EventRecord[] {
  return apiEvents.map(mapEventApiToRecord);
}

export function mapMonitoringSeries(points: MonitoringPoint[], keys: string[]) {
  const rows = new Map<string, Record<string, string | number>>();
  for (const point of points) {
    const time = point.data_time ? new Date(point.data_time).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" }) : "--:--";
    const row = rows.get(time) ?? { label: time };
    if (keys.includes(point.data_type)) {
      row[point.data_type] = point.data_value;
    }
    rows.set(time, row);
  }
  return Array.from(rows.values());
}
