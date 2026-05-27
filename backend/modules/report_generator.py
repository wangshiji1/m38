import os
import json
from datetime import datetime
from typing import Dict, Any, List
import markdown
from jinja2 import Template
from config import settings

class ReportGenerator:
    def __init__(self):
        self.output_dir = settings.output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def generate_infringement_report(self, analysis_result: Dict[str, Any],
                                       format: str = "json") -> Dict[str, Any]:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_id = f"infringement_report_{timestamp}"

        report_data = {
            "report_id": report_id,
            "generated_at": datetime.now().isoformat(),
            "report_type": "infringement_analysis",
            "summary": self._create_summary(analysis_result),
            "detailed_analysis": analysis_result,
            "recommendations": self._generate_recommendations(analysis_result)
        }

        filename = f"{report_id}.{format}"
        filepath = os.path.join(self.output_dir, filename)

        if format == "json":
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)
        elif format == "html":
            html_content = self._generate_html_report(report_data)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)
        elif format == "markdown":
            md_content = self._generate_markdown_report(report_data)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(md_content)

        return {
            "report_id": report_id,
            "filepath": filepath,
            "filename": filename,
            "format": format,
            "report_data": report_data
        }

    def generate_comparison_report(self, comparison_result: Dict[str, Any],
                                    format: str = "json") -> Dict[str, Any]:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_id = f"comparison_report_{timestamp}"

        report_data = {
            "report_id": report_id,
            "generated_at": datetime.now().isoformat(),
            "report_type": "patent_comparison",
            "comparison_data": comparison_result,
            "visualization_data": self._create_visualization_data(comparison_result)
        }

        filename = f"{report_id}.{format}"
        filepath = os.path.join(self.output_dir, filename)

        if format == "json":
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)
        elif format == "html":
            html_content = self._generate_comparison_html(report_data)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)

        return {
            "report_id": report_id,
            "filepath": filepath,
            "filename": filename,
            "format": format,
            "report_data": report_data
        }

    def _create_summary(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "target_patent": analysis.get("target_patent", ""),
            "total_patents_analyzed": analysis.get("total_comparisons", 0),
            "high_risk_count": analysis.get("high_risk_count", 0),
            "medium_risk_count": analysis.get("medium_risk_count", 0),
            "low_risk_count": analysis.get("low_risk_count", 0),
            "overall_risk": analysis.get("risk_assessment", {}).get("overall_risk", "unknown"),
            "risk_summary": analysis.get("risk_assessment", {}).get("summary", "")
        }

    def _generate_recommendations(self, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        base_recommendations = analysis.get("risk_assessment", {}).get("recommendations", [])
        risk_level = analysis.get("risk_assessment", {}).get("overall_risk", "low")

        detailed_recommendations = []

        for i, rec in enumerate(base_recommendations):
            detailed_recommendations.append({
                "priority": "high" if risk_level == "high" else ("medium" if risk_level == "medium" else "low"),
                "recommendation": rec,
                "category": self._categorize_recommendation(rec)
            })

        high_risk_patents = analysis.get("risk_assessment", {}).get("high_risk_patents", [])
        for patent_id in high_risk_patents[:3]:
            detailed_recommendations.append({
                "priority": "critical",
                "recommendation": f"Immediate review of patent {patent_id} recommended",
                "category": "urgent"
            })

        return detailed_recommendations

    def _categorize_recommendation(self, text: str) -> str:
        if any(kw in text.lower() for kw in ["attorney", "legal", "consult"]):
            return "legal"
        elif any(kw in text.lower() for kw in ["design", "around", "modify"]):
            return "technical"
        elif any(kw in text.lower() for kw in ["monitor", "review", "track"]):
            return "monitoring"
        else:
            return "general"

    def _create_visualization_data(self, comparison: Dict[str, Any]) -> Dict[str, Any]:
        patents = comparison.get("patents", [])
        matrix = comparison.get("similarity_matrix", [])

        nodes = []
        for i, p in enumerate(patents):
            nodes.append({
                "id": p.get("patent_id", f"patent_{i}"),
                "label": p.get("patent_id", f"Patent {i+1}"),
                "size": p.get("claims_count", 10)
            })

        edges = []
        for i in range(len(matrix)):
            for j in range(i+1, len(matrix)):
                similarity = matrix[i][j]
                if similarity > 0.3:
                    edges.append({
                        "source": patents[i].get("patent_id", f"patent_{i}"),
                        "target": patents[j].get("patent_id", f"patent_{j}"),
                        "value": float(similarity),
                        "label": f"{similarity:.2f}"
                    })

        return {
            "network": {"nodes": nodes, "edges": edges},
            "heatmap": {
                "labels": [p.get("patent_id") for p in patents],
                "matrix": matrix
            }
        }

    def _generate_markdown_report(self, report_data: Dict[str, Any]) -> str:
        summary = report_data.get("summary", {})

        md = f"""# Patent Infringement Analysis Report

**Report ID:** {report_data.get('report_id', 'N/A')}
**Generated:** {report_data.get('generated_at', 'N/A')}

## Executive Summary

- **Target Patent:** {summary.get('target_patent', 'N/A')}
- **Total Patents Analyzed:** {summary.get('total_patents_analyzed', 0)}
- **Overall Risk Level:** {summary.get('overall_risk', 'unknown').upper()}

### Risk Breakdown

| Risk Level | Count |
|------------|-------|
| High Risk | {summary.get('high_risk_count', 0)} |
| Medium Risk | {summary.get('medium_risk_count', 0)} |
| Low Risk | {summary.get('low_risk_count', 0)} |

## Risk Assessment

{summary.get('risk_summary', 'No summary available.')}

## Recommendations

"""

        recommendations = report_data.get('recommendations', [])
        for rec in recommendations:
            priority = rec.get('priority', 'medium').upper()
            md += f"- **[{priority}]** {rec.get('recommendation', '')}\n"

        md += "\n## Detailed Analysis\n\n"

        comparisons = report_data.get('detailed_analysis', {}).get('comparisons', [])
        for comp in comparisons[:10]:
            risk = comp.get('risk_level', 'unknown').upper()
            md += f"""### {comp.get('compared_patent', 'Unknown')} (Risk: {risk})

- **Overall Similarity:** {comp.get('overall_similarity', 0):.2%}
- **Max Claim Similarity:** {comp.get('max_similarity', 0):.2%}
- **Matched Claims:** {comp.get('total_matched_claims', 0)}

"""

        return md

    def _generate_html_report(self, report_data: Dict[str, Any]) -> str:
        md_content = self._generate_markdown_report(report_data)
        html_content = markdown.markdown(md_content, extensions=['tables'])

        html_template = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Patent Infringement Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 1000px; margin: 0 auto; padding: 20px; }}
        h1 {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; margin-top: 30px; }}
        h3 {{ color: #7f8c8d; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
        th {{ background-color: #3498db; color: white; }}
        .risk-high {{ color: #e74c3c; font-weight: bold; }}
        .risk-medium {{ color: #f39c12; font-weight: bold; }}
        .risk-low {{ color: #27ae60; font-weight: bold; }}
    </style>
</head>
<body>
{html_content}
</body>
</html>
"""
        return html_template

    def _generate_comparison_html(self, report_data: Dict[str, Any]) -> str:
        comparison = report_data.get("comparison_data", {})
        patents = comparison.get("patents", [])
        matrix = comparison.get("similarity_matrix", [])

        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Patent Comparison Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; }}
        h1 {{ color: #2c3e50; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: center; }}
        th {{ background-color: #3498db; color: white; }}
        .sim-high {{ background-color: #ffcccc; }}
        .sim-medium {{ background-color: #ffffcc; }}
        .sim-low {{ background-color: #ccffcc; }}
    </style>
</head>
<body>
    <h1>Patent Comparison Report</h1>
    <p>Report ID: {report_data.get('report_id', 'N/A')}</p>
    <p>Generated: {report_data.get('generated_at', 'N/A')}</p>

    <h2>Similarity Matrix</h2>
    <table>
        <tr><th>Patent</th>
"""

        for p in patents:
            html += f"<th>{p.get('patent_id', '')}</th>"
        html += "</tr>"

        for i, row in enumerate(matrix):
            html += f"<tr><th>{patents[i].get('patent_id', '')}</th>"
            for j, val in enumerate(row):
                cell_class = "sim-high" if val > 0.7 else ("sim-medium" if val > 0.5 else "sim-low")
                html += f"<td class='{cell_class}'>{val:.2f}</td>"
            html += "</tr>"

        html += """
    </table>
</body>
</html>
"""
        return html

    def list_reports(self) -> List[Dict[str, Any]]:
        reports = []
        for filename in os.listdir(self.output_dir):
            if filename.endswith(('.json', '.html', '.md')):
                filepath = os.path.join(self.output_dir, filename)
                stats = os.stat(filepath)
                reports.append({
                    "filename": filename,
                    "filepath": filepath,
                    "size": stats.st_size,
                    "modified": datetime.fromtimestamp(stats.st_mtime).isoformat(),
                    "type": "infringement" if "infringement" in filename else "comparison"
                })

        return sorted(reports, key=lambda x: x["modified"], reverse=True)

    def get_report(self, filename: str) -> Optional[Dict[str, Any]]:
        filepath = os.path.join(self.output_dir, filename)
        if not os.path.exists(filepath):
            return None

        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        return {
            "filename": filename,
            "content": content,
            "format": filename.split('.')[-1]
        }
