from app.pdf_generator import generate_project_pdf
from fastapi import FastAPI
from app.database.db import engine, Base

# Import models so SQLAlchemy knows them
from app.models.user import User
from app.models.project import Project
from app.models.space import Space
from app.models.material import Material

from fastapi import Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.project import Project
from app.models.space import Space
from app.models.material import Material
from app.models.material_used import MaterialUsed
from sqlalchemy import func



app = FastAPI(title="Architectique Interiors Backend")

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)

@app.get("/")
def root():
    return {"status": "Backend running successfully"}
@app.post("/projects")
def create_project(
    client_name: str,
    project_name: str,
    location: str,
    project_type: str,
    db: Session = Depends(get_db)
):
    project = Project(
        client_name=client_name,
        project_name=project_name,
        location=location,
        project_type=project_type
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@app.get("/projects")
def get_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).all()
    return projects

@app.post("/projects/{project_id}/spaces")
def add_space(
    project_id: int,
    space_type: str,
    space_name: str = None,
    length: float = None,
    width: float = None,
    height: float = None,
    db: Session = Depends(get_db)
):
    space = Space(
        project_id=project_id,
        space_type=space_type,
        space_name=space_name,
        length=length,
        width=width,
        height=height
    )
    db.add(space)
    db.commit()
    db.refresh(space)
    return space

@app.get("/projects/{project_id}/spaces")
def get_spaces(project_id: int, db: Session = Depends(get_db)):
    spaces = db.query(Space).filter(Space.project_id == project_id).all()
    return spaces

@app.post("/materials")
def create_material(
    category: str,
    name: str,
    brand: str,
    unit: str,
    rate: float,
    quality: str = "Standard",
    wastage_percent: float = 0.0,
    is_active: bool = True,
    db: Session = Depends(get_db)
):
    material = Material(
        category=category,
        name=name,
        brand=brand,
        unit=unit,
        rate=rate,
        quality=quality,
        wastage_percent=wastage_percent,
        is_active=is_active
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return material

@app.get("/materials")
def get_materials(db: Session = Depends(get_db)):
    materials = db.query(Material).all()
    return materials

@app.post("/spaces/{space_id}/materials")
def add_material_to_space(
    space_id: int,
    material_id: int,
    quantity: float,
    db: Session = Depends(get_db)
):
    material = db.query(Material).filter(Material.id == material_id).first()
    space = db.query(Space).filter(Space.id == space_id).first()

    if not material:
        return {"error": "Material not found"}

    if not space:
        return {"error": "Space not found"}

    cost = quantity * material.rate * (1 + material.wastage_percent / 100)

    material_used = MaterialUsed(
        space_id=space_id,
        material_id=material_id,
        quantity=quantity,
        rate_used=material.rate,
        cost=cost
    )

    db.add(material_used)
    db.commit()

    # 🔥 AUTO UPDATE SPACE TOTAL COST
    total_cost = db.query(func.sum(MaterialUsed.cost))\
                   .filter(MaterialUsed.space_id == space_id)\
                   .scalar() or 0

    space.final_cost = total_cost
    db.commit()

    db.refresh(material_used)
    db.refresh(space)

    return {
        "material_used": material_used,
        "space_total_cost": space.final_cost
    }

@app.post("/projects/{project_id}/design-fee")
def apply_design_fee(
    project_id: int,
    fee_type: str,   # "PERCENT" or "FIXED"
    fee_value: float,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(Project.id == project_id).first()

    if not project:
        return {"error": "Project not found"}

    fee_type = fee_type.upper()  # make it case-insensitive

    if fee_type == "PERCENT":
        if fee_value < 0 or fee_value > 30:
            return {"error": "Design fee percent must be between 0 and 30"}
        fee_amount = project.total_cost * (fee_value / 100)

    elif fee_type == "FIXED":
        if fee_value < 0:
            return {"error": "Fixed design fee cannot be negative"}
        fee_amount = fee_value

    else:
        return {"error": "Invalid fee type. Use PERCENT or FIXED"}

    project.design_fee_type = fee_type
    project.design_fee_value = fee_value
    project.design_fee_amount = fee_amount

    db.commit()
    db.refresh(project)

    return {
        "project_id": project.id,
        "project_total": project.total_cost,
        "design_fee_type": project.design_fee_type,
        "design_fee_value": project.design_fee_value,
        "design_fee_amount": project.design_fee_amount,
        "subtotal": project.total_cost + project.design_fee_amount
    }

@app.post("/projects/{project_id}/recalculate-total")
def recalculate_project_total(
    project_id: int,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(Project.id == project_id).first()

    if not project:
        return {"error": "Project not found"}

    total = db.query(func.sum(Space.final_cost))\
              .filter(Space.project_id == project_id)\
              .scalar() or 0

    project.total_cost = total
    db.commit()
    db.refresh(project)

    return {
        "project_id": project.id,
        "project_total": project.total_cost
    }

@app.post("/projects/{project_id}/apply-gst")
def apply_gst(
    project_id: int,
    gst_enabled: bool = True,
    gst_percent: float = 18.0,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(Project.id == project_id).first()

    if not project:
        return {"error": "Project not found"}

    subtotal = project.total_cost + project.design_fee_amount

    if gst_enabled:
        gst_amount = subtotal * (gst_percent / 100)
    else:
        gst_amount = 0.0

    project.gst_enabled = gst_enabled
    project.gst_percent = gst_percent
    project.gst_amount = gst_amount
    project.grand_total = subtotal + gst_amount

    db.commit()
    db.refresh(project)

    return {
        "project_id": project.id,
        "project_total": project.total_cost,
        "design_fee": project.design_fee_amount,
        "subtotal": subtotal,
        "gst_enabled": project.gst_enabled,
        "gst_percent": project.gst_percent,
        "gst_amount": project.gst_amount,
        "grand_total": project.grand_total
    }

@app.post("/projects/{project_id}/generate-pdf")
def generate_pdf(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()

    if not project:
        return {"error": "Project not found"}

    pdf_path = generate_project_pdf(project)

    return {
        "message": "PDF generated successfully",
        "pdf_path": pdf_path
    }

