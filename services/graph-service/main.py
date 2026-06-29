"""
Graph Service - Knowledge Graph + Entity Extraction
Port: 8002
Dependencies: Neo4j
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import uvicorn
import os
import logging
import re

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Graph Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Models
class EntityRequest(BaseModel):
    text: str


class Entity(BaseModel):
    name: str
    type: str  # PATIENT, DISEASE, FINDING, etc.
    properties: Dict = {}


class RelationRequest(BaseModel):
    source: str
    target: str
    relation_type: str
    properties: Dict = {}


class GraphQueryRequest(BaseModel):
    query: str
    query_type: str  # PATIENT_DISEASE, DISEASE_PATIENT, etc.


# Lazy-loaded Neo4j driver
_driver = None


def get_driver():
    global _driver
    if _driver is None:
        from neo4j import GraphDatabase
        
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "pacs_neo4j_pass")
        
        logger.info(f"[Neo4j] Connecting to {uri}")
        _driver = GraphDatabase.driver(uri, auth=(user, password))
    return _driver


# Medical entity patterns (Vietnamese)
DISEASE_PATTERNS = [
    r"viêm phổi",
    r"lao phổi",
    r"ung thư phổi",
    r"tràn dịch màng phổi",
    r"khí phế thũng",
    r"bệnh phổi tắc nghẽn",
    r"hen phế quản",
    r"u phổi",
    r"nhiễm trùng",
    r"nhiễm khuẩn",
]

ANATOMY_PATTERNS = [
    r"phổi",
    r"tim",
    r"gan",
    r"thận",
    r"não",
    r"xương",
    r"khớp",
    r"dạ dày",
    r"ruột",
]


def extract_entities_from_text(text: str) -> List[Entity]:
    """Extract medical entities from Vietnamese text"""
    entities = []
    text_lower = text.lower()
    
    # Extract diseases
    for pattern in DISEASE_PATTERNS:
        if re.search(pattern, text_lower):
            entities.append(Entity(
                name=pattern,
                type="DISEASE",
                properties={"source": "text_extraction"}
            ))
    
    # Extract anatomy
    for pattern in ANATOMY_PATTERNS:
        if re.search(pattern, text_lower):
            entities.append(Entity(
                name=pattern,
                type="ANATOMY",
                properties={"source": "text_extraction"}
            ))
    
    return entities


# Health check
@app.get("/health")
async def health():
    try:
        driver = get_driver()
        with driver.session() as session:
            result = session.run("RETURN 1 AS test")
            result.single()
        return {"status": "ok", "service": "graph-service", "neo4j": "connected"}
    except Exception as e:
        return {"status": "ok", "service": "graph-service", "neo4j": str(e)}


# Entity endpoints
@app.post("/entities/extract", response_model=List[Entity])
async def extract_entities(req: EntityRequest):
    """Extract entities từ text"""
    try:
        entities = extract_entities_from_text(req.text)
        return entities
    except Exception as e:
        logger.error(f"Entity extraction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/entities/create")
async def create_entity(entity: Entity):
    """Tạo entity trong graph"""
    try:
        driver = get_driver()
        with driver.session() as session:
            session.run(
                """
                MERGE (n:%s {name: $name})
                SET n += $properties
                """ % entity.type,
                name=entity.name,
                properties=entity.properties,
            )
        return {"status": "ok", "entity": entity.name}
    except Exception as e:
        logger.error(f"Create entity error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Relation endpoints
@app.post("/relations/create")
async def create_relation(req: RelationRequest):
    """Tạo relation giữa 2 entities"""
    try:
        driver = get_driver()
        with driver.session() as session:
            session.run(
                """
                MATCH (a {name: $source}), (b {name: $target})
                MERGE (a)-[r:%s]->(b)
                SET r += $properties
                """ % req.relation_type,
                source=req.source,
                target=req.target,
                properties=req.properties,
            )
        return {"status": "ok", "relation": f"{req.source} -> {req.target}"}
    except Exception as e:
        logger.error(f"Create relation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Query endpoints
@app.post("/query")
async def query_graph(req: GraphQueryRequest):
    """Query graph database"""
    try:
        driver = get_driver()
        with driver.session() as session:
            if req.query_type == "PATIENT_DISEASE":
                result = session.run(
                    """
                    MATCH (p:PATIENT)-[:HAS_DISEASE]->(d:DISEASE)
                    WHERE p.name CONTAINS $query
                    RETURN p.name AS patient, d.name AS disease
                    """,
                    query=req.query,
                )
                return [{"patient": r["patient"], "disease": r["disease"]} for r in result]
            
            elif req.query_type == "DISEASE_PATIENT":
                result = session.run(
                    """
                    MATCH (p:PATIENT)-[:HAS_DISEASE]->(d:DISEASE)
                    WHERE d.name CONTAINS $query
                    RETURN p.name AS patient, d.name AS disease
                    """,
                    query=req.query,
                )
                return [{"patient": r["patient"], "disease": r["disease"]} for r in result]
            
            else:
                raise HTTPException(status_code=400, detail=f"Unknown query type: {req.query_type}")
                
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Graph query error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/patients/{patient_id}/diseases")
async def get_patient_diseases(patient_id: str):
    """Lấy danh sách bệnh của bệnh nhân"""
    try:
        driver = get_driver()
        with driver.session() as session:
            result = session.run(
                """
                MATCH (p:PATIENT {id: $patient_id})-[:HAS_DISEASE]->(d:DISEASE)
                RETURN d.name AS disease, d.confidence AS confidence
                """,
                patient_id=patient_id,
            )
            return [{"disease": r["disease"], "confidence": r["confidence"]} for r in result]
    except Exception as e:
        logger.error(f"Get patient diseases error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Initialize graph from database
@app.post("/init/from-database")
async def init_from_database():
    """Initialize graph from PostgreSQL database"""
    try:
        import psycopg2
        
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME", "pacs_db"),
            user=os.getenv("DB_USER", "pacs_user"),
            password=os.getenv("DB_PASS", "pacs_pass"),
        )
        cur = conn.cursor()
        
        # Get patients
        cur.execute("SELECT id, name FROM patients LIMIT 100")
        patients = cur.fetchall()
        
        # Get reports
        cur.execute("""
            SELECT dr.id, dr.study_id, s.patient_id, dr.findings, dr.conclusion
            FROM diagnostic_reports dr
            JOIN studies s ON dr.study_id = s.id
            LIMIT 100
        """)
        reports = cur.fetchall()
        
        cur.close()
        conn.close()
        
        driver = get_driver()
        with driver.session() as session:
            # Create patient nodes
            for patient_id, name in patients:
                session.run(
                    "MERGE (p:PATIENT {id: $id}) SET p.name = $name",
                    id=patient_id,
                    name=name,
                )
            
            # Create disease nodes and relationships from reports
            for report_id, study_id, patient_id, findings, conclusion in reports:
                text = f"{findings or ''} {conclusion or ''}"
                entities = extract_entities_from_text(text)
                
                for entity in entities:
                    if entity.type == "DISEASE":
                        session.run(
                            """
                            MERGE (d:DISEASE {name: $disease})
                            WITH d
                            MATCH (p:PATIENT {id: $patient_id})
                            MERGE (p)-[:HAS_DISEASE]->(d)
                            """,
                            disease=entity.name,
                            patient_id=patient_id,
                        )
        
        return {
            "status": "ok",
            "patients": len(patients),
            "reports": len(reports),
        }
        
    except Exception as e:
        logger.error(f"Init from database error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
