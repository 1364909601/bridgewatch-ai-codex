"""
Seed script for a local BridgeWatch AI demo database.

Usage:
    python -m app.seed.seed_data

The script is intentionally idempotent: running it multiple times keeps the
same demo rows and tops up missing data without duplicating records.
"""

import asyncio
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_factory
from app.models.event_record import EventRecord
from app.models.fusion_result import FusionResult
from app.models.inference_task import InferenceTask
from app.models.model_version import ModelVersion
from app.models.monitoring_data import MonitoringData
from app.models.object_info import ObjectInfo
from app.models.video_info import VideoInfo
from app.services.auth_service import AuthService
from app.utils.id_generator import (
    generate_event_id,
    generate_fusion_id,
    generate_model_id,
    generate_object_id,
    generate_task_id,
    generate_video_id,
)


DEMO_OBJECTS = [
    ("南京长江大桥 #B-001", "bridge", "长江航道主桥区"),
    ("杭州湾跨海大桥 #B-023", "bridge", "跨海通道重点监测区"),
    ("青岛胶州湾大桥 #B-015", "bridge", "城市快速路桥梁群"),
    ("厦门演武大桥 #B-008", "bridge", "滨海普通桥梁"),
    ("海沧隧道 #T-009", "tunnel", "海沧进岛方向隧道"),
    ("南山隧道 #T-011", "tunnel", "山区高速隧道"),
]

DEMO_MODELS = [
    ("BridgeWatch Vision", "vision", "1.4.2", "active", "普通桥梁四类事件识别"),
    ("Ship Collision Fusion", "fusion", "0.8.6", "active", "船撞融合预警原型"),
    ("Tunnel Guard", "tunnel", "0.6.1", "active", "隧道环境与交通联动判断"),
]


async def get_or_create_object(db: AsyncSession, name: str, object_type: str, location: str) -> ObjectInfo:
    result = await db.execute(select(ObjectInfo).where(ObjectInfo.object_name == name))
    obj = result.scalar_one_or_none()
    if obj:
        return obj

    obj = ObjectInfo(
        object_id=generate_object_id(),
        object_name=name,
        object_type=object_type,
        location_desc=location,
        status="active",
    )
    db.add(obj)
    await db.flush()
    return obj


async def seed_objects(db: AsyncSession) -> dict[str, ObjectInfo]:
    objects: dict[str, ObjectInfo] = {}
    for name, object_type, location in DEMO_OBJECTS:
        objects[name] = await get_or_create_object(db, name, object_type, location)
    await db.commit()
    return objects


async def get_or_create_video(
    db: AsyncSession,
    obj: ObjectInfo,
    name: str,
    capture_time: datetime,
    duration: int,
    scene: str,
) -> VideoInfo:
    result = await db.execute(select(VideoInfo).where(VideoInfo.video_name == name))
    video = result.scalar_one_or_none()
    if video:
        return video

    video = VideoInfo(
        video_id=generate_video_id(),
        object_id=obj.object_id,
        video_name=name,
        file_url=f"/files/videos/{name}.mp4",
        capture_time=capture_time,
        duration_seconds=duration,
        resolution="1920x1080",
        scene_type=scene,
        preprocess_status="done",
    )
    db.add(video)
    await db.flush()
    return video


async def seed_videos(db: AsyncSession, objects: dict[str, ObjectInfo]) -> dict[str, VideoInfo]:
    now = datetime.now()
    video_specs = [
        ("南京长江大桥 #B-001", "南京长江大桥-主桥区巡检-01", now - timedelta(hours=5), 420, "day"),
        ("杭州湾跨海大桥 #B-023", "杭州湾跨海大桥-雨雾巡检-01", now - timedelta(hours=4), 360, "rain_fog"),
        ("青岛胶州湾大桥 #B-015", "青岛胶州湾大桥-交通巡检-01", now - timedelta(hours=3), 480, "day"),
        ("厦门演武大桥 #B-008", "厦门演武大桥-夜间巡检-01", now - timedelta(hours=2), 300, "night"),
        ("海沧隧道 #T-009", "海沧隧道-环境联动-01", now - timedelta(hours=1), 240, "night"),
        ("南山隧道 #T-011", "南山隧道-交通巡检-01", now - timedelta(minutes=45), 260, "day"),
    ]

    videos: dict[str, VideoInfo] = {}
    for object_name, video_name, capture_time, duration, scene in video_specs:
        videos[video_name] = await get_or_create_video(
            db,
            objects[object_name],
            video_name,
            capture_time,
            duration,
            scene,
        )
    await db.commit()
    return videos


async def get_or_create_event(
    db: AsyncSession,
    obj: ObjectInfo,
    video: VideoInfo,
    event_type: str,
    risk: str,
    scene: str,
    event_time: datetime,
    start: int,
    end: int,
    desc: str,
    review_status: str = "pending",
) -> EventRecord:
    result = await db.execute(
        select(EventRecord).where(
            EventRecord.video_id == video.video_id,
            EventRecord.event_type == event_type,
            EventRecord.start_second == start,
        )
    )
    event = result.scalar_one_or_none()
    if event:
        return event

    event = EventRecord(
        event_id=generate_event_id(),
        object_id=obj.object_id,
        video_id=video.video_id,
        event_type=event_type,
        risk_level=risk,
        scene_type=scene,
        event_time=event_time,
        start_second=start,
        end_second=end,
        thumbnail_url=None,
        clip_url=None,
        result_desc=desc,
        review_status=review_status,
    )
    db.add(event)
    await db.flush()
    return event


async def seed_events(
    db: AsyncSession,
    objects: dict[str, ObjectInfo],
    videos: dict[str, VideoInfo],
) -> list[EventRecord]:
    now = datetime.now()
    event_specs = [
        (
            "南京长江大桥 #B-001",
            "南京长江大桥-主桥区巡检-01",
            "collapse",
            "high",
            "day",
            now - timedelta(minutes=12),
            126,
            148,
            "桥面几何线形突变，结构应变同步上升 18%，建议立即人工复核。",
        ),
        (
            "杭州湾跨海大桥 #B-023",
            "杭州湾跨海大桥-雨雾巡检-01",
            "deformation",
            "medium",
            "rain_fog",
            now - timedelta(minutes=18),
            64,
            92,
            "雨雾场景下桥面边缘曲率异常，连续 5 帧超过形变阈值。",
        ),
        (
            "青岛胶州湾大桥 #B-015",
            "青岛胶州湾大桥-交通巡检-01",
            "congestion",
            "low",
            "day",
            now - timedelta(minutes=24),
            180,
            242,
            "车流密度升高，平均速度降至 18km/h，暂未达到高风险阈值。",
            "reviewed",
        ),
        (
            "厦门演武大桥 #B-008",
            "厦门演武大桥-夜间巡检-01",
            "fire",
            "high",
            "night",
            now - timedelta(minutes=31),
            52,
            76,
            "夜间可见光检测到火点区域，热源温升明显，应进入应急复核队列。",
        ),
        (
            "南京长江大桥 #B-001",
            "南京长江大桥-主桥区巡检-01",
            "ship_collision",
            "medium",
            "day",
            now - timedelta(minutes=38),
            218,
            252,
            "船舶靠近桥墩一级保护圈，视频轨迹与 AIS 偏航同时抬升。",
        ),
        (
            "海沧隧道 #T-009",
            "海沧隧道-环境联动-01",
            "smoke",
            "medium",
            "night",
            now - timedelta(minutes=44),
            94,
            118,
            "隧道中段烟雾特征增强，CO 指数上升且照度下降。",
        ),
        (
            "南山隧道 #T-011",
            "南山隧道-交通巡检-01",
            "stopped_vehicle",
            "low",
            "day",
            now - timedelta(minutes=51),
            144,
            176,
            "右侧车道出现短时异常停留，联动交通流量未形成拥堵。",
            "reviewed",
        ),
    ]

    events: list[EventRecord] = []
    for object_name, video_name, event_type, risk, scene, event_time, start, end, desc, *status in event_specs:
        events.append(
            await get_or_create_event(
                db,
                objects[object_name],
                videos[video_name],
                event_type,
                risk,
                scene,
                event_time,
                start,
                end,
                desc,
                status[0] if status else "pending",
            )
        )
    await db.commit()
    return events


async def seed_models(db: AsyncSession) -> dict[str, ModelVersion]:
    models: dict[str, ModelVersion] = {}
    for name, model_type, version, status, remark in DEMO_MODELS:
        result = await db.execute(
            select(ModelVersion).where(
                ModelVersion.model_name == name,
                ModelVersion.model_version == version,
            )
        )
        model = result.scalar_one_or_none()
        if not model:
            model = ModelVersion(
                model_id=generate_model_id(),
                model_name=name,
                model_type=model_type,
                model_version=version,
                status=status,
                publish_time=datetime.now() - timedelta(days=14),
                remark=remark,
            )
            db.add(model)
            await db.flush()
        models[name] = model
    await db.commit()
    return models


async def seed_tasks(
    db: AsyncSession,
    videos: dict[str, VideoInfo],
    models: dict[str, ModelVersion],
) -> None:
    task_specs = [
        ("UAV 批量推理", "success", "南京长江大桥-主桥区巡检-01", "BridgeWatch Vision", 90, None),
        ("夜雨样本重评", "running", "杭州湾跨海大桥-雨雾巡检-01", "BridgeWatch Vision", 50, None),
        ("船撞融合复算", "queued", "南京长江大桥-主桥区巡检-01", "Ship Collision Fusion", None, None),
        ("隧道联动回放", "failed", "海沧隧道-环境联动-01", "Tunnel Guard", None, "视频片段缺少第 118 秒后的环境数据"),
    ]
    now = datetime.now()

    for task_name, status, video_name, model_name, minutes_ago, error in task_specs:
        result = await db.execute(select(InferenceTask).where(InferenceTask.task_name == task_name))
        if result.scalar_one_or_none():
            continue

        start_time = now - timedelta(minutes=minutes_ago) if minutes_ago else None
        end_time = start_time + timedelta(minutes=12) if status == "success" and start_time else None
        task = InferenceTask(
            task_id=generate_task_id(),
            video_id=videos[video_name].video_id,
            model_id=models[model_name].model_id,
            task_name=task_name,
            task_status=status,
            start_time=start_time,
            end_time=end_time,
            result_summary="已识别 2 条事件并写入事件中心" if status == "success" else None,
            error_message=error,
        )
        db.add(task)
    await db.commit()


async def seed_monitoring_data(db: AsyncSession, objects: dict[str, ObjectInfo]) -> None:
    demo_series = {
        "南京长江大桥 #B-001": {
            "impact": [12, 16, 22, 36, 48, 42],
            "strain": [34, 38, 42, 55, 64, 59],
            "clearance": [88, 74, 63, 54, 47, 51],
        },
        "海沧隧道 #T-009": {
            "co": [42, 45, 51, 58, 49, 46],
            "lux": [156, 151, 143, 131, 138, 145],
            "traffic": [1256, 1198, 1082, 986, 1034, 1112],
        },
    }
    now = datetime.now().replace(second=0, microsecond=0)

    for object_name, series in demo_series.items():
        obj = objects[object_name]
        for data_type, values in series.items():
            existing = await db.execute(
                select(MonitoringData)
                .where(MonitoringData.object_id == obj.object_id, MonitoringData.data_type == data_type)
                .limit(1)
            )
            if existing.scalar_one_or_none():
                continue

            for index, value in enumerate(values):
                db.add(
                    MonitoringData(
                        object_id=obj.object_id,
                        data_type=data_type,
                        data_time=now - timedelta(minutes=(len(values) - index) * 2),
                        data_value=value,
                    )
                )
    await db.commit()


async def seed_fusion(
    db: AsyncSession,
    objects: dict[str, ObjectInfo],
    events: list[EventRecord],
) -> None:
    ship_event = next((event for event in events if event.event_type == "ship_collision"), None)
    tunnel_event = next((event for event in events if event.event_type == "smoke"), None)
    fusion_specs = [
        (
            objects["南京长江大桥 #B-001"],
            ship_event.event_id if ship_event else None,
            "ship_collision",
            86,
            "high",
            "AIS 接近度 34 + 视频净距 26 + 应变峰值 21 + 振动异常 5",
        ),
        (
            objects["南京长江大桥 #B-001"],
            ship_event.event_id if ship_event else None,
            "ship_collision",
            72,
            "medium",
            "船舶驶离保护圈后风险回落，仍建议保留人工复核记录",
        ),
        (
            objects["海沧隧道 #T-009"],
            tunnel_event.event_id if tunnel_event else None,
            "tunnel",
            68,
            "medium",
            "烟雾识别 + CO 抬升 + 照度下降触发联动判断",
        ),
    ]

    for obj, related_event_id, fusion_type, score, risk, rule_desc in fusion_specs:
        existing = await db.execute(
            select(FusionResult)
            .where(
                FusionResult.object_id == obj.object_id,
                FusionResult.fusion_type == fusion_type,
                FusionResult.rule_desc == rule_desc,
            )
            .limit(1)
        )
        if existing.scalar_one_or_none():
            continue

        db.add(
            FusionResult(
                fusion_id=generate_fusion_id(),
                object_id=obj.object_id,
                related_event_id=related_event_id,
                fusion_type=fusion_type,
                score=score,
                risk_level=risk,
                rule_desc=rule_desc,
                fusion_time=datetime.now(),
            )
        )
    await db.commit()


async def main() -> None:
    print("Seeding local demo database...")
    async with async_session_factory() as session:
        await AuthService.seed_users(session)
        objects = await seed_objects(session)
        print(f"  Objects ready: {len(objects)}")
        videos = await seed_videos(session, objects)
        print(f"  Videos ready: {len(videos)}")
        events = await seed_events(session, objects, videos)
        print(f"  Events ready: {len(events)}")
        models = await seed_models(session)
        print(f"  Models ready: {len(models)}")
        await seed_tasks(session, videos, models)
        print("  Tasks ready")
        await seed_monitoring_data(session, objects)
        print("  Monitoring data ready")
        await seed_fusion(session, objects, events)
        print("  Fusion results ready")
    print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(main())
