from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from typing import List, Optional
import os
import uuid
from pydantic import BaseModel

from config import settings
from modules import (
    PDFParser,
    ClaimExtractor,
    TextVectorizer,
    VectorDatabase,
    InfringementAnalyzer,
    ReportGenerator,
    OCREngine
)

app = FastAPI(title="Patent Analysis API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pdf_parser = PDFParser()
claim_extractor = ClaimExtractor()
vectorizer = TextVectorizer()
vector_db = VectorDatabase()
infringement_analyzer = InfringementAnalyzer(vectorizer, vector_db)
report_generator = ReportGenerator()
ocr_engine = OCREngine()


class InfringementRequest(BaseModel):
    target_patent_id: str
    compared_patent_ids: Optional[List[str]] = None
    threshold: float = 0.7


class ComparisonRequest(BaseModel):
    patent_ids: List[str]


class ReportRequest(BaseModel):
    analysis_result: dict
    format: str = "json"


class SearchRequest(BaseModel):
    query: str
    top_k: int = 10
    search_type: str = "all"


@app.get("/")
async def root():
    return {"message": "Patent Analysis System API", "version": "1.0.0"}


@app.get("/api/stats")
async def get_stats():
    return vector_db.get_stats()


@app.post("/api/upload")
async def upload_patents(files: List[UploadFile] = File(...)):
    results = []

    for file in files:
        if not file.filename.endswith('.pdf'):
            results.append({
                "filename": file.filename,
                "success": False,
                "error": "Only PDF files are allowed"
            })
            continue

        file_path = os.path.join(settings.upload_dir, f"{uuid.uuid4()}_{file.filename}")

        try:
            with open(file_path, "wb") as f:
                content = await file.read()
                f.write(content)

            parsed_data = pdf_parser.parse_pdf(file_path)
            claims_data = claim_extractor.extract_claims(parsed_data)
            claim_vectors = vectorizer.vectorize_patent_claims(claims_data)
            full_vectors = vectorizer.vectorize_patent_full(parsed_data)

            all_vectors = {
                "claim_vectors": claim_vectors.get("claim_vectors", {}),
                "section_vectors": full_vectors.get("section_vectors", {})
            }

            patent_id = vector_db.add_patent(parsed_data, all_vectors)

            results.append({
                "filename": file.filename,
                "success": True,
                "patent_id": patent_id,
                "total_claims": claims_data.get("total_claims", 0),
                "independent_claims": len(claims_data.get("independent_claims", [])),
                "patent_number": parsed_data.get("patent_number", "")
            })

        except Exception as e:
            results.append({
                "filename": file.filename,
                "success": False,
                "error": str(e)
            })
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)

    return {"total": len(files), "results": results}


@app.get("/api/patents")
async def list_patents(limit: int = 100, offset: int = 0):
    patents = vector_db.list_all_patents(limit=limit, offset=offset)
    return {"total": len(patents), "patents": patents}


@app.get("/api/patents/{patent_id}")
async def get_patent(patent_id: str):
    patent = vector_db.get_patent(patent_id)
    if not patent:
        raise HTTPException(status_code=404, detail="Patent not found")

    claims = vector_db.get_patent_claims(patent_id)
    return {"patent": patent, "claims": claims}


@app.delete("/api/patents/{patent_id}")
async def delete_patent(patent_id: str):
    success = vector_db.delete_patent(patent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Patent not found or could not be deleted")
    return {"success": True, "message": f"Patent {patent_id} deleted successfully"}


@app.get("/api/patents/{patent_id}/claims")
async def get_patent_claims(patent_id: str):
    claims = vector_db.get_patent_claims(patent_id)
    return {"patent_id": patent_id, "claims": claims}


@app.post("/api/analyze/infringement")
async def analyze_infringement(request: InfringementRequest):
    result = infringement_analyzer.analyze_infringement(
        target_patent_id=request.target_patent_id,
        compared_patent_ids=request.compared_patent_ids,
        threshold=request.threshold
    )

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


@app.post("/api/analyze/comparison")
async def compare_patents(request: ComparisonRequest):
    if len(request.patent_ids) < 2:
        raise HTTPException(status_code=400, detail="At least 2 patents required for comparison")

    result = infringement_analyzer.compare_multiple_patents(request.patent_ids)

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


@app.post("/api/search")
async def semantic_search(request: SearchRequest):
    results = vector_db.semantic_search(
        query_text=request.query,
        vectorizer=vectorizer,
        top_k=request.top_k,
        search_type=request.search_type
    )
    return results


@app.post("/api/reports/infringement")
async def generate_infringement_report(
    analysis_result: dict,
    format: str = Query("json", enum=["json", "html", "markdown"])
):
    result = report_generator.generate_infringement_report(
        analysis_result=analysis_result,
        format=format
    )
    return result


@app.post("/api/reports/comparison")
async def generate_comparison_report(
    comparison_result: dict,
    format: str = Query("json", enum=["json", "html"])
):
    result = report_generator.generate_comparison_report(
        comparison_result=comparison_result,
        format=format
    )
    return result


@app.get("/api/reports")
async def list_reports():
    reports = report_generator.list_reports()
    return {"total": len(reports), "reports": reports}


@app.get("/api/reports/{filename}")
async def get_report(filename: str):
    report = report_generator.get_report(filename)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@app.get("/api/reports/download/{filename}")
async def download_report(filename: str):
    filepath = os.path.join(settings.output_dir, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Report not found")

    return FileResponse(
        filepath,
        media_type="application/octet-stream",
        filename=filename
    )


@app.post("/api/reset")
async def reset_database():
    success = vector_db.reset_database()
    return {"success": success}


@app.get("/api/ocr/status")
async def get_ocr_status():
    return ocr_engine.get_ocr_status()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
