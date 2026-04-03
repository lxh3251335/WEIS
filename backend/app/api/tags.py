from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_admin, get_current_user
from app.models.report import ReportItem
from app.models.tag import TagCategory, TaskTag
from app.models.user import User
from pydantic import BaseModel

router = APIRouter(prefix="/tags", tags=["标签"])


class TagOut(BaseModel):
    id: int
    name: str
    category_id: int | None
    category_name: str | None = None
    usage_count: int = 0

    model_config = {"from_attributes": True}


class TagCreate(BaseModel):
    name: str
    category_id: int | None = None


class TagUpdate(BaseModel):
    name: str | None = None
    category_id: int | None = None


class TagCategoryOut(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


class TagGroupedOut(BaseModel):
    category_id: int | None
    category_name: str
    tags: list[TagOut]


@router.get("", response_model=list[TagOut])
async def list_tags(
    keyword: str | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    query = select(TaskTag).order_by(TaskTag.name)
    if keyword:
        query = query.where(TaskTag.name.contains(keyword))
    result = await db.execute(query)
    tags = result.scalars().all()

    tag_ids = [t.id for t in tags]
    usage_q = await db.execute(
        select(ReportItem.tag_id, func.count(ReportItem.id))
        .where(ReportItem.tag_id.in_(tag_ids))
        .group_by(ReportItem.tag_id)
    )
    usage_map = dict(usage_q.all())

    cat_ids = set(t.category_id for t in tags if t.category_id)
    cat_map = {}
    if cat_ids:
        cats_q = await db.execute(select(TagCategory).where(TagCategory.id.in_(cat_ids)))
        cat_map = {c.id: c.name for c in cats_q.scalars().all()}

    out = []
    for tag in tags:
        out.append(TagOut(
            id=tag.id, name=tag.name, category_id=tag.category_id,
            category_name=cat_map.get(tag.category_id),
            usage_count=usage_map.get(tag.id, 0),
        ))
    return out


@router.get("/grouped", response_model=list[TagGroupedOut])
async def list_tags_grouped(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """按分类分组返回标签，用于写日报时的智能选择"""
    tags_q = await db.execute(select(TaskTag).order_by(TaskTag.name))
    tags = tags_q.scalars().all()

    tag_ids = [t.id for t in tags]
    usage_q = await db.execute(
        select(ReportItem.tag_id, func.count(ReportItem.id))
        .where(ReportItem.tag_id.in_(tag_ids))
        .group_by(ReportItem.tag_id)
    )
    usage_map = dict(usage_q.all())

    cats_q = await db.execute(select(TagCategory).order_by(TagCategory.id))
    categories = cats_q.scalars().all()
    cat_map = {c.id: c.name for c in categories}

    grouped = {}
    for tag in tags:
        cat_id = tag.category_id
        cat_name = cat_map.get(cat_id, "未分类") if cat_id else "未分类"
        key = (cat_id, cat_name)
        if key not in grouped:
            grouped[key] = []
        grouped[key].append(TagOut(
            id=tag.id, name=tag.name, category_id=tag.category_id,
            category_name=cat_name, usage_count=usage_map.get(tag.id, 0),
        ))

    result = []
    for (cat_id, cat_name), tag_list in grouped.items():
        tag_list.sort(key=lambda x: -x.usage_count)
        result.append(TagGroupedOut(category_id=cat_id, category_name=cat_name, tags=tag_list))

    result.sort(key=lambda x: (x.category_id is None, x.category_id or 0))
    return result


@router.get("/frequent", response_model=list[TagOut])
async def list_frequent_tags(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取当前用户最常用的标签（基于使用频率排序）"""
    from app.models.report import DailyReport

    freq_q = await db.execute(
        select(ReportItem.tag_id, func.count(ReportItem.id).label("cnt"))
        .join(DailyReport, ReportItem.daily_report_id == DailyReport.id)
        .where(DailyReport.user_id == user.id, ReportItem.tag_id.isnot(None))
        .group_by(ReportItem.tag_id)
        .order_by(func.count(ReportItem.id).desc())
        .limit(10)
    )
    freq_list = freq_q.all()

    if not freq_list:
        return []

    tag_ids = [r[0] for r in freq_list]
    tags_q = await db.execute(select(TaskTag).where(TaskTag.id.in_(tag_ids)))
    tags_map = {t.id: t for t in tags_q.scalars().all()}

    cat_ids = set(t.category_id for t in tags_map.values() if t.category_id)
    cat_map = {}
    if cat_ids:
        cats_q = await db.execute(select(TagCategory).where(TagCategory.id.in_(cat_ids)))
        cat_map = {c.id: c.name for c in cats_q.scalars().all()}

    result = []
    for tag_id, cnt in freq_list:
        tag = tags_map.get(tag_id)
        if tag:
            result.append(TagOut(
                id=tag.id, name=tag.name, category_id=tag.category_id,
                category_name=cat_map.get(tag.category_id),
                usage_count=cnt,
            ))
    return result


@router.post("", response_model=TagOut)
async def create_tag(
    data: TagCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    existing = await db.execute(select(TaskTag).where(TaskTag.name == data.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="标签已存在")
    tag = TaskTag(name=data.name, category_id=data.category_id, created_by=user.id)
    db.add(tag)
    await db.flush()
    await db.refresh(tag)
    return TagOut(id=tag.id, name=tag.name, category_id=tag.category_id, usage_count=0)


@router.put("/{tag_id}", response_model=TagOut)
async def update_tag(
    tag_id: int, data: TagUpdate,
    db: AsyncSession = Depends(get_db), _=Depends(get_current_admin),
):
    tag = await db.get(TaskTag, tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="标签不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(tag, field, value)
    await db.flush()
    await db.refresh(tag)
    return TagOut(id=tag.id, name=tag.name, category_id=tag.category_id)


@router.delete("/{tag_id}")
async def delete_tag(
    tag_id: int,
    db: AsyncSession = Depends(get_db), _=Depends(get_current_admin),
):
    tag = await db.get(TaskTag, tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="标签不存在")
    await db.delete(tag)
    return {"message": "删除成功"}


# ---- 标签分类 ----

@router.get("/categories", response_model=list[TagCategoryOut])
async def list_categories(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    result = await db.execute(select(TagCategory).order_by(TagCategory.id))
    return result.scalars().all()


@router.post("/categories", response_model=TagCategoryOut)
async def create_category(
    name: str = Query(...),
    db: AsyncSession = Depends(get_db), _=Depends(get_current_admin),
):
    cat = TagCategory(name=name)
    db.add(cat)
    await db.flush()
    await db.refresh(cat)
    return cat
