"""
Search Companies — Busca empresas en Apollo.io según criterios de prospección.

Uso:
    python tools/search_companies.py --industry "Technology" --employee-min 10 --employee-max 500 --location "United States" --limit 50

Opciones:
    --industry TEXT        Industria(s) separadas por coma
    --employee-min INT     Mínimo de empleados
    --employee-max INT     Máximo de empleados
    --location TEXT        Ubicación (país, ciudad, etc.)
    --keywords TEXT        Palabras clave separadas por coma
    --limit INT            Número máximo de empresas (default: 50)
    --output FILE          Archivo de salida (default: .tmp/companies_raw.json)
"""

import argparse
import json
import os
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv()

APOLLO_API_KEY = os.getenv("APOLLO_API_KEY")
APOLLO_BASE_URL = "https://api.apollo.io/api/v1"
TMP_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp")


def search_companies(industry=None, employee_min=None, employee_max=None,
                     location=None, keywords=None, limit=50):
    """Busca empresas en Apollo.io con los filtros dados."""
    if not APOLLO_API_KEY:
        print("Error: APOLLO_API_KEY no configurada en .env")
        sys.exit(1)

    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "X-Api-Key": APOLLO_API_KEY,
    }

    # Construir filtros
    body = {
        "page": 1,
        "per_page": min(limit, 25),  # Apollo max 25 por página
    }

    if industry:
        body["q_organization_keyword_tags"] = [i.strip() for i in industry.split(",")]

    if employee_min is not None or employee_max is not None:
        ranges = []
        if employee_min is not None and employee_max is not None:
            ranges.append(f"{employee_min},{employee_max}")
        elif employee_min is not None:
            ranges.append(f"{employee_min},")
        else:
            ranges.append(f",{employee_max}")
        body["organization_num_employees_ranges"] = ranges

    if location:
        body["organization_locations"] = [loc.strip() for loc in location.split(",")]

    if keywords:
        if "q_organization_keyword_tags" in body:
            body["q_organization_keyword_tags"].extend([k.strip() for k in keywords.split(",")])
        else:
            body["q_organization_keyword_tags"] = [k.strip() for k in keywords.split(",")]

    all_companies = []
    seen_domains = set()
    page = 1
    max_pages = (limit // 25) + 1

    print(f"Buscando empresas en Apollo.io...")
    print(f"  Filtros: industry={industry}, employees={employee_min}-{employee_max}, location={location}")

    while page <= max_pages and len(all_companies) < limit:
        body["page"] = page

        try:
            resp = requests.post(
                f"{APOLLO_BASE_URL}/organizations/search",
                headers=headers,
                json=body,
                timeout=30,
            )

            if resp.status_code == 429:
                print(f"  Rate limit alcanzado. Esperando 60s...")
                time.sleep(60)
                continue

            resp.raise_for_status()
            data = resp.json()

        except requests.exceptions.RequestException as e:
            print(f"  Error en API: {e}")
            if page > 1:
                break
            sys.exit(1)

        organizations = data.get("organizations", [])
        if not organizations:
            break

        for org in organizations:
            domain = org.get("primary_domain", "")
            if domain and domain not in seen_domains:
                seen_domains.add(domain)
                company = {
                    "apollo_id": org.get("id", ""),
                    "name": org.get("name", ""),
                    "domain": domain,
                    "industry": org.get("industry", ""),
                    "employee_count": org.get("estimated_num_employees", 0),
                    "location": _format_location(org),
                    "linkedin_url": org.get("linkedin_url", ""),
                    "description": (org.get("short_description") or "")[:300],
                    "founded_year": org.get("founded_year"),
                    "annual_revenue": org.get("annual_revenue_printed", ""),
                    "technologies": org.get("technology_names", [])[:10],
                }
                all_companies.append(company)

                if len(all_companies) >= limit:
                    break

        pagination = data.get("pagination", {})
        total_pages = pagination.get("total_pages", 1)
        print(f"  Página {page}/{min(max_pages, total_pages)}: {len(organizations)} resultados")

        if page >= total_pages:
            break

        page += 1
        time.sleep(1)  # Respetar rate limits

    print(f"\nTotal: {len(all_companies)} empresas encontradas (únicas por dominio)")
    return all_companies


def _format_location(org):
    """Formatea la ubicación de una organización."""
    parts = []
    if org.get("city"):
        parts.append(org["city"])
    if org.get("state"):
        parts.append(org["state"])
    if org.get("country"):
        parts.append(org["country"])
    return ", ".join(parts) if parts else ""


def save_results(companies, output_path):
    """Guarda resultados en JSON."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(companies, f, ensure_ascii=False, indent=2)
    print(f"Resultados guardados en: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Buscar empresas en Apollo.io")
    parser.add_argument("--industry", help="Industria(s) separadas por coma")
    parser.add_argument("--employee-min", type=int, help="Mínimo de empleados")
    parser.add_argument("--employee-max", type=int, help="Máximo de empleados")
    parser.add_argument("--location", help="Ubicación (país, ciudad)")
    parser.add_argument("--keywords", help="Palabras clave separadas por coma")
    parser.add_argument("--limit", type=int, default=50, help="Máximo de empresas (default: 50)")
    parser.add_argument("--output", default=os.path.join(TMP_DIR, "companies_raw.json"),
                        help="Archivo de salida")
    args = parser.parse_args()

    companies = search_companies(
        industry=args.industry,
        employee_min=args.employee_min,
        employee_max=args.employee_max,
        location=args.location,
        keywords=args.keywords,
        limit=args.limit,
    )

    if companies:
        save_results(companies, args.output)
    else:
        print("No se encontraron empresas con los criterios dados.")


if __name__ == "__main__":
    main()
