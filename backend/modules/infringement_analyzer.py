import numpy as np
from typing import List, Dict, Any, Tuple, Optional, Set
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    from rapidfuzz import fuzz, process
    FUZZY_AVAILABLE = True
except ImportError:
    FUZZY_AVAILABLE = False
    print("Warning: rapidfuzz not installed, fuzzy matching disabled")

class InfringementAnalyzer:
    def __init__(self, vectorizer, vector_db):
        self.vectorizer = vectorizer
        self.vector_db = vector_db
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=10000,
            ngram_range=(1, 3),
            stop_words='english'
        )
        
        self.equivalent_terms = self._build_equivalent_terms_dict()
        self.function_equivalents = self._build_function_equivalents()
        self.technical_effect_keywords = self._build_technical_effect_keywords()

    def _build_equivalent_terms_dict(self) -> Dict[str, List[str]]:
        return {
            "processor": ["cpu", "central processing unit", "microprocessor", "controller", "processing unit"],
            "memory": ["storage", "ram", "rom", "memory device", "storage device", "buffer"],
            "network": ["communication network", "computer network", "data network", "internet"],
            "database": ["data store", "data repository", "storage system", "db"],
            "server": ["host", "server computer", "server device", "backend"],
            "client": ["user device", "client device", "terminal", "user terminal"],
            "display": ["screen", "monitor", "display device", "visual output"],
            "sensor": ["detector", "sensing device", "sensing unit", "transducer"],
            "transmitter": ["sender", "transmission unit", "transmitting device"],
            "receiver": ["recipient", "receiving unit", "receiving device"],
            "module": ["unit", "component", "element", "subsystem", "block"],
            "algorithm": ["method", "process", "procedure", "routine"],
            "interface": ["port", "connection point", "interconnection", "communication port"],
            "circuit": ["circuitry", "electrical circuit", "electronic circuit"],
            "software": ["program", "application", "app", "computer program"],
            "method": ["process", "technique", "procedure", "approach"],
            "system": ["apparatus", "device", "arrangement", "configuration"],
            "device": ["apparatus", "system", "unit", "instrument"],
            "user": ["person", "individual", "operator", "end user"],
            "data": ["information", "content", "dataset"],
            "signal": ["data signal", "communication signal", "transmission"],
        }

    def _build_function_equivalents(self) -> Dict[str, List[str]]:
        return {
            "determining": ["calculating", "computing", "deriving", "estimating", "figuring out"],
            "transmitting": ["sending", "forwarding", "transferring", "passing", "communicating"],
            "receiving": ["obtaining", "getting", "acquiring", "accepting"],
            "storing": ["saving", "recording", "maintaining", "preserving"],
            "processing": ["handling", "manipulating", "operating on", "transforming"],
            "comparing": ["matching", "contrasting", "evaluating against"],
            "generating": ["creating", "producing", "forming", "developing"],
            "identifying": ["recognizing", "detecting", "determining", "locating"],
            "selecting": ["choosing", "picking", "selecting", "opting for"],
            "updating": ["modifying", "changing", "altering", "adjusting"],
            "analyzing": ["examining", "evaluating", "inspecting", "studying"],
            "controlling": ["regulating", "managing", "directing", "governing"],
            "monitoring": ["tracking", "observing", "watching", "supervising"],
            "configuring": ["setting up", "arranging", "organizing", "preparing"],
            "retrieving": ["fetching", "getting back", "recovering", "extracting"],
            "encrypting": ["encoding", "ciphering", "scrambling", "securing"],
            "decrypting": ["decoding", "deciphering", "unscrambling"],
            "connecting": ["linking", "coupling", "joining", "attaching"],
            "disconnecting": ["unlinking", "decoupling", "separating"],
            "filtering": ["screening", "sifting", "sorting", "selecting"],
            "sorting": ["ordering", "arranging", "organizing", "categorizing"],
        }

    def _build_technical_effect_keywords(self) -> Dict[str, List[str]]:
        return {
            "efficiency": ["efficient", "efficiently", "efficiency", "performance", "throughput"],
            "accuracy": ["accurate", "accurately", "accuracy", "precision", "precise"],
            "speed": ["fast", "quick", "rapid", "swift", "expedite"],
            "cost": ["cheap", "inexpensive", "low cost", "cost-effective", "economical"],
            "reliability": ["reliable", "dependable", "robust", "stable"],
            "security": ["secure", "safe", "protected", "encrypted"],
            "flexibility": ["flexible", "adaptable", "versatile", "configurable"],
            "simplicity": ["simple", "easy", "straightforward", "uncomplicated"],
            "scalability": ["scalable", "expandable", "extensible"],
            "usability": ["user-friendly", "easy to use", "intuitive"],
        }

    def analyze_infringement(self, target_patent_id: str,
                              compared_patent_ids: List[str] = None,
                              threshold: float = 0.7) -> Dict[str, Any]:
        target_claims = self.vector_db.get_patent_claims(target_patent_id)
        if not target_claims:
            return {"error": f"Target patent {target_patent_id} not found or has no claims"}

        target_core_claims = [c for c in target_claims if c.get("metadata", {}).get("type") == "core_claims"]
        target_regular_claims = [c for c in target_claims if c.get("metadata", {}).get("type") != "core_claims"]

        target_claim_elements = {}
        for claim in target_regular_claims:
            claim_num = claim.get("metadata", {}).get("claim_number")
            if claim_num:
                target_claim_elements[claim_num] = self._extract_claim_elements(claim.get("text", ""))

        if compared_patent_ids:
            comparison_results = []
            for compared_id in compared_patent_ids:
                result = self._compare_patents(target_patent_id, compared_id, target_claims, target_claim_elements)
                comparison_results.append(result)
        else:
            comparison_results = self._find_similar_patents(target_claims, threshold, target_claim_elements)

        risk_assessment = self._assess_risk(comparison_results)

        return {
            "target_patent": target_patent_id,
            "total_comparisons": len(comparison_results),
            "high_risk_count": len([r for r in comparison_results if r.get("risk_level") == "high"]),
            "medium_risk_count": len([r for r in comparison_results if r.get("risk_level") == "medium"]),
            "low_risk_count": len([r for r in comparison_results if r.get("risk_level") == "low"]),
            "comparisons": sorted(comparison_results, key=lambda x: x.get("overall_similarity", 0), reverse=True),
            "risk_assessment": risk_assessment,
            "target_claims_summary": {
                "total_claims": len(target_regular_claims),
                "has_core_claims": len(target_core_claims) > 0
            }
        }

    def _compare_patents(self, target_id: str, compared_id: str,
                         target_claims: List[Dict[str, Any]],
                         target_claim_elements: Dict[int, Any] = None) -> Dict[str, Any]:
        compared_claims = self.vector_db.get_patent_claims(compared_id)
        if not compared_claims:
            return {
                "compared_patent": compared_id,
                "error": "Compared patent not found or has no claims",
                "overall_similarity": 0,
                "risk_level": "low"
            }

        compared_claim_elements = {}
        for claim in compared_claims:
            claim_num = claim.get("metadata", {}).get("claim_number")
            if claim_num:
                compared_claim_elements[claim_num] = self._extract_claim_elements(claim.get("text", ""))

        claim_similarities = []
        matched_claims = []
        element_matches = []

        for target_claim in target_claims:
            if not target_claim.get("embedding"):
                continue

            target_emb = np.array(target_claim["embedding"])
            target_claim_num = target_claim.get("metadata", {}).get("claim_number", 0)
            target_text = target_claim.get("text", "")

            best_match = None
            best_similarity = 0
            best_element_match = None

            for compared_claim in compared_claims:
                if not compared_claim.get("embedding"):
                    continue

                compared_emb = np.array(compared_claim["embedding"])
                compared_text = compared_claim.get("text", "")
                compared_num = compared_claim.get("metadata", {}).get("claim_number", 0)

                semantic_similarity = self.vectorizer.compute_similarity(target_emb, compared_emb)

                fuzzy_similarity = self._fuzzy_match_score(target_text, compared_text)

                element_similarity = 0
                element_match_details = None
                if target_claim_elements and compared_num in compared_claim_elements:
                    target_elems = target_claim_elements.get(target_claim_num, {})
                    compared_elems = compared_claim_elements.get(compared_num, {})
                    element_similarity, element_match_details = self._compare_claim_elements(target_elems, compared_elems)

                combined_similarity = (
                    semantic_similarity * 0.4 +
                    fuzzy_similarity * 0.3 +
                    element_similarity * 0.3
                )

                if combined_similarity > best_similarity:
                    best_similarity = combined_similarity
                    best_match = {
                        "claim_number": compared_num,
                        "text": compared_text[:200],
                        "similarity": combined_similarity,
                        "semantic_similarity": semantic_similarity,
                        "fuzzy_similarity": fuzzy_similarity,
                        "element_similarity": element_similarity
                    }
                    best_element_match = element_match_details

            if best_match and best_similarity > 0.3:
                claim_similarities.append(best_similarity)
                matched_entry = {
                    "target_claim": target_claim_num,
                    "target_text": target_text[:200],
                    "matched_claim": best_match,
                    "similarity": best_similarity
                }
                if best_element_match:
                    matched_entry["element_matches"] = best_element_match
                matched_claims.append(matched_entry)

        overall_similarity = np.mean(claim_similarities) if claim_similarities else 0

        element_overlap = self._analyze_element_overlap(target_claims, compared_claims)
        function_equivalence = self._analyze_function_equivalence(target_claims, compared_claims)
        doctrine_of_equivalents = self._apply_doctrine_of_equivalents(target_claims, compared_claims)

        combined_score = (
            overall_similarity * 0.4 +
            element_overlap.get("cosine_similarity", 0) * 0.25 +
            function_equivalence.get("equivalence_score", 0) * 0.25 +
            doctrine_of_equivalents.get("doctrine_score", 0) * 0.1
        )

        risk_level = self._determine_risk_level(combined_score, element_overlap)

        return {
            "compared_patent": compared_id,
            "overall_similarity": float(combined_score),
            "raw_semantic_similarity": float(np.mean(claim_similarities)) if claim_similarities else 0,
            "max_similarity": float(max(claim_similarities)) if claim_similarities else 0,
            "average_similarity": float(np.mean(claim_similarities)) if claim_similarities else 0,
            "element_overlap": element_overlap,
            "function_equivalence": function_equivalence,
            "doctrine_of_equivalents": doctrine_of_equivalents,
            "risk_level": risk_level,
            "matched_claims": matched_claims[:10],
            "total_matched_claims": len(matched_claims),
            "similar_above_threshold": len([s for s in claim_similarities if s >= 0.7])
        }

    def _extract_claim_elements(self, claim_text: str) -> Dict[str, Any]:
        elements = {
            "preamble": self._extract_preamble(claim_text),
            "transition": self._extract_transition(claim_text),
            "components": self._extract_components(claim_text),
            "steps": self._extract_steps(claim_text),
            "functions": self._extract_functions(claim_text),
            "technical_effects": self._extract_technical_effects(claim_text),
            "limitations": self._extract_limitations(claim_text)
        }
        return elements

    def _extract_preamble(self, text: str) -> str:
        transition_patterns = [
            r'\s*(?:comprising|comprises|including|includes|consisting of|consisting essentially of)\s*[,:]',
            r'\s*wherein\s+',
        ]
        for pattern in transition_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return text[:match.start()].strip()
        return text[:100].strip()

    def _extract_transition(self, text: str) -> str:
        transitions = [
            r'(comprising|comprises|including|includes)',
            r'(consisting of|consisting essentially of)',
        ]
        for pattern in transitions:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        return ""

    def _extract_components(self, text: str) -> List[str]:
        component_patterns = [
            r'\b(?:a|an|the)\s+((?:\w+\s+){1,4}(?:module|unit|component|element|device|system|apparatus))\b',
            r'\b((?:\w+\s+){1,3}(?:circuit|circuitry|mechanism|assembly))\b',
        ]
        components = []
        for pattern in component_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            components.extend([m.strip() for m in matches if m.strip()])
        return list(set(components))[:10]

    def _extract_steps(self, text: str) -> List[str]:
        step_patterns = [
            r'\b(?:step\s+of\s+|steps?\s+(?:of|to)\s+)?(\w+ing\s+(?:\w+\s+){0,5}\w+)\b',
        ]
        steps = []
        for pattern in step_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            steps.extend([m.strip() for m in matches if m.strip()])
        return list(set(steps))[:10]

    def _extract_functions(self, text: str) -> List[str]:
        func_patterns = [
            r'\b(\w+ing)\b',
            r'\b(?:configured\s+to\s+|adapted\s+to\s+|operable\s+to\s+)(\w+(?:\s+\w+){0,3})\b',
        ]
        functions = []
        for pattern in func_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            functions.extend([m.strip() for m in matches if m.strip() and len(m) > 3])
        return list(set(functions))[:15]

    def _extract_technical_effects(self, text: str) -> List[str]:
        effects = []
        for effect_type, keywords in self.technical_effect_keywords.items():
            for kw in keywords:
                if kw.lower() in text.lower():
                    effects.append(effect_type)
                    break
        return list(set(effects))

    def _extract_limitations(self, text: str) -> List[str]:
        limitation_patterns = [
            r'\b(?:wherein|whereby|further\s+comprising|further\s+including)\s+(.{0,100}?)(?:\.|,|;|and\s|or\s)',
        ]
        limitations = []
        for pattern in limitation_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            limitations.extend([m.strip() for m in matches if len(m.strip()) > 10])
        return list(set(limitations))[:5]

    def _compare_claim_elements(self, elem1: Dict[str, Any], elem2: Dict[str, Any]) -> Tuple[float, Dict[str, Any]]:
        scores = []
        details = {}

        for field in ["components", "steps", "functions", "technical_effects"]:
            list1 = elem1.get(field, [])
            list2 = elem2.get(field, [])
            
            if not list1 or not list2:
                scores.append(0)
                details[field] = {"matched": [], "match_count": 0, "total": len(list1)}
                continue

            matched_items = []
            for item1 in list1:
                best_match, best_score = self._find_equivalent_match(item1, list2)
                if best_score > 0.6:
                    matched_items.append({"original": item1, "matched": best_match, "score": best_score})

            overlap_score = len(matched_items) / max(len(list1), 1)
            scores.append(overlap_score)
            details[field] = {
                "matched": matched_items,
                "match_count": len(matched_items),
                "total": len(list1),
                "similarity": overlap_score
            }

        overall_score = np.mean(scores) if scores else 0
        return overall_score, details

    def _find_equivalent_match(self, term: str, candidates: List[str]) -> Tuple[str, float]:
        term_lower = term.lower()
        best_match = None
        best_score = 0

        equivalent_list = [term_lower]
        for base_term, equivalents in self.equivalent_terms.items():
            if base_term in term_lower:
                equivalent_list.extend(equivalents)
            for eq in equivalents:
                if eq in term_lower:
                    equivalent_list.extend([base_term] + equivalents)

        for candidate in candidates:
            cand_lower = candidate.lower()
            
            exact_score = 0
            if cand_lower == term_lower:
                exact_score = 1.0
            elif term_lower in cand_lower or cand_lower in term_lower:
                exact_score = 0.8

            equiv_score = 0
            for eq in equivalent_list:
                if eq in cand_lower:
                    equiv_score = max(equiv_score, 0.7)
                    break

            fuzzy_score = 0
            if FUZZY_AVAILABLE:
                fuzzy_score = fuzz.token_sort_ratio(term_lower, cand_lower) / 100.0

            combined = max(exact_score, equiv_score, fuzzy_score * 0.6)
            
            if combined > best_score:
                best_score = combined
                best_match = candidate

        return best_match, best_score

    def _fuzzy_match_score(self, text1: str, text2: str) -> float:
        if not FUZZY_AVAILABLE:
            return 0
        
        try:
            ratio = fuzz.token_sort_ratio(text1, text2) / 100.0
            partial_ratio = fuzz.partial_ratio(text1, text2) / 100.0
            return max(ratio, partial_ratio * 0.8)
        except:
            return 0

    def _analyze_function_equivalence(self, claims1: List[Dict[str, Any]],
                                       claims2: List[Dict[str, Any]]) -> Dict[str, Any]:
        functions1 = []
        functions2 = []

        for claim in claims1:
            text = claim.get("text", "")
            functions1.extend(self._extract_functions(text))

        for claim in claims2:
            text = claim.get("text", "")
            functions2.extend(self._extract_functions(text))

        matched_functions = []
        for func1 in functions1:
            func1_lower = func1.lower()
            equivalents = [func1_lower]
            
            for base_func, eq_list in self.function_equivalents.items():
                if base_func in func1_lower:
                    equivalents.extend(eq_list)
                for eq in eq_list:
                    if eq in func1_lower:
                        equivalents.extend([base_func] + eq_list)

            for func2 in functions2:
                func2_lower = func2.lower()
                for eq in equivalents:
                    if eq in func2_lower or func2_lower in eq:
                        matched_functions.append({
                            "function1": func1,
                            "function2": func2,
                            "match_type": "equivalent" if eq != func1_lower else "exact"
                        })
                        break

        unique_matches = list({(m["function1"], m["function2"]): m for m in matched_functions}.values())
        
        equivalence_score = len(unique_matches) / max(len(functions1), 1) if functions1 else 0

        return {
            "equivalence_score": float(min(equivalence_score, 1.0)),
            "total_functions1": len(functions1),
            "total_functions2": len(functions2),
            "matched_count": len(unique_matches),
            "matched_functions": unique_matches[:10]
        }

    def _apply_doctrine_of_equivalents(self, claims1: List[Dict[str, Any]],
                                        claims2: List[Dict[str, Any]]) -> Dict[str, Any]:
        doctrine_score = 0
        analyses = []

        for claim1 in claims1[:5]:
            text1 = claim1.get("text", "")
            elem1 = self._extract_claim_elements(text1)
            
            best_analysis = None
            best_score = 0

            for claim2 in claims2[:5]:
                text2 = claim2.get("text", "")
                elem2 = self._extract_claim_elements(text2)

                function_match = self._check_function_identity(elem1, elem2)
                way_match = self._check_way_similarity(elem1, elem2)
                result_match = self._check_result_similarity(elem1, elem2)

                trio_score = (function_match + way_match + result_match) / 3.0

                if trio_score > best_score:
                    best_score = trio_score
                    best_analysis = {
                        "function_match": function_match,
                        "way_match": way_match,
                        "result_match": result_match,
                        "trio_score": trio_score,
                        "claim_pair": f"{claim1.get('metadata', {}).get('claim_number')} vs {claim2.get('metadata', {}).get('claim_number')}"
                    }

            if best_analysis:
                analyses.append(best_analysis)
                doctrine_score = max(doctrine_score, best_score)

        return {
            "doctrine_score": float(doctrine_score),
            "analyses": analyses,
            "applies_doctrine": doctrine_score > 0.6
        }

    def _check_function_identity(self, elem1: Dict[str, Any], elem2: Dict[str, Any]) -> float:
        functions1 = elem1.get("functions", [])
        functions2 = elem2.get("functions", [])

        if not functions1:
            return 0

        matched = 0
        for f1 in functions1:
            for f2 in functions2:
                if self._functions_equivalent(f1, f2):
                    matched += 1
                    break

        return matched / len(functions1)

    def _check_way_similarity(self, elem1: Dict[str, Any], elem2: Dict[str, Any]) -> float:
        components1 = set([c.lower() for c in elem1.get("components", [])])
        components2 = set([c.lower() for c in elem2.get("components", [])])

        if not components1:
            return 0

        equivalent_components = 0
        for c1 in components1:
            for c2 in components2:
                if self._components_equivalent(c1, c2):
                    equivalent_components += 1
                    break

        return equivalent_components / len(components1)

    def _check_result_similarity(self, elem1: Dict[str, Any], elem2: Dict[str, Any]) -> float:
        effects1 = set(elem1.get("technical_effects", []))
        effects2 = set(elem2.get("technical_effects", []))

        if not effects1:
            return 0.5

        common_effects = effects1 & effects2
        return len(common_effects) / len(effects1)

    def _functions_equivalent(self, f1: str, f2: str) -> bool:
        f1_lower = f1.lower()
        f2_lower = f2.lower()

        if f1_lower == f2_lower:
            return True

        for base_func, equivalents in self.function_equivalents.items():
            all_eqs = [base_func] + equivalents
            has_f1 = any(eq in f1_lower for eq in all_eqs)
            has_f2 = any(eq in f2_lower for eq in all_eqs)
            if has_f1 and has_f2:
                return True

        if FUZZY_AVAILABLE:
            return fuzz.ratio(f1_lower, f2_lower) > 70

        return False

    def _components_equivalent(self, c1: str, c2: str) -> bool:
        c1_lower = c1.lower()
        c2_lower = c2.lower()

        if c1_lower == c2_lower:
            return True

        for base_term, equivalents in self.equivalent_terms.items():
            all_eqs = [base_term] + equivalents
            has_c1 = any(eq in c1_lower for eq in all_eqs)
            has_c2 = any(eq in c2_lower for eq in all_eqs)
            if has_c1 and has_c2:
                return True

        if FUZZY_AVAILABLE:
            return fuzz.token_sort_ratio(c1_lower, c2_lower) > 75

        return False

    def _find_similar_patents(self, target_claims: List[Dict[str, Any]],
                               threshold: float,
                               target_claim_elements: Dict[int, Any]) -> List[Dict[str, Any]]:
        results = []

        for target_claim in target_claims[:5]:
            if not target_claim.get("embedding"):
                continue

            target_emb = np.array(target_claim["embedding"])
            similar = self.vector_db.search_similar_claims(target_emb, top_k=20)

            for item in similar:
                patent_id = item.get("metadata", {}).get("patent_number")
                if patent_id and item.get("similarity", 0) >= threshold * 0.5:
                    results.append({
                        "patent_id": patent_id,
                        "similarity": item.get("similarity", 0),
                        "claim_snippet": item.get("document", "")[:100]
                    })

        patent_scores = {}
        for result in results:
            pid = result["patent_id"]
            if pid not in patent_scores:
                patent_scores[pid] = []
            patent_scores[pid].append(result["similarity"])

        comparisons = []
        target_id = target_claims[0].get("metadata", {}).get("patent_number", "")
        for pid, scores in patent_scores.items():
            avg_score = np.mean(scores)
            if avg_score >= threshold * 0.6 and pid != target_id:
                comparison = self._compare_patents(target_id, pid, target_claims, target_claim_elements)
                comparisons.append(comparison)

        return comparisons

    def _analyze_element_overlap(self, claims1: List[Dict[str, Any]],
                                  claims2: List[Dict[str, Any]]) -> Dict[str, Any]:
        text1 = " ".join([c.get("text", "") for c in claims1])
        text2 = " ".join([c.get("text", "") for c in claims2])

        keywords1 = self._extract_keywords(text1)
        keywords2 = self._extract_keywords(text2)

        expanded_keywords1 = self._expand_with_equivalents(keywords1)
        expanded_keywords2 = self._expand_with_equivalents(keywords2)

        common_keywords = set(expanded_keywords1.keys()) & set(expanded_keywords2.keys())
        total_keywords = set(expanded_keywords1.keys()) | set(expanded_keywords2.keys())

        jaccard = len(common_keywords) / len(total_keywords) if total_keywords else 0

        try:
            tfidf_matrix = self.tfidf_vectorizer.fit_transform([text1, text2])
            cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        except:
            cosine_sim = 0

        return {
            "jaccard_similarity": float(jaccard),
            "cosine_similarity": float(cosine_sim),
            "common_keywords_count": len(common_keywords),
            "common_keywords": list(common_keywords)[:20]
        }

    def _expand_with_equivalents(self, keywords: Dict[str, int]) -> Dict[str, int]:
        expanded = dict(keywords)

        for keyword, freq in keywords.items():
            for base_term, equivalents in self.equivalent_terms.items():
                if base_term in keyword or keyword in base_term:
                    for eq in equivalents:
                        expanded[eq] = expanded.get(eq, 0) + freq // 2

        return expanded

    def _extract_keywords(self, text: str, top_n: int = 50) -> Dict[str, int]:
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        word_freq = {}
        stop_words = set(['the', 'and', 'for', 'are', 'with', 'that', 'from', 'said',
                          'claim', 'claims', 'wherein', 'comprising', 'including',
                          'the', 'and', 'of', 'to', 'a', 'in', 'is', 'it', 'as', 'be',
                          'on', 'by', 'an', 'or', 'at', 'which', 'are', 'this', 'that'])

        for word in words:
            if word not in stop_words:
                word_freq[word] = word_freq.get(word, 0) + 1

        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return dict(sorted_words[:top_n])

    def _determine_risk_level(self, combined_score: float,
                               element_overlap: Dict[str, Any]) -> str:
        if combined_score >= 0.7:
            return "high"
        elif combined_score >= 0.5:
            return "medium"
        else:
            return "low"

    def _assess_risk(self, comparisons: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not comparisons:
            return {
                "overall_risk": "low",
                "summary": "No similar patents found.",
                "recommendations": ["Monitor for new patent filings in this area."]
            }

        high_risk = [c for c in comparisons if c.get("risk_level") == "high"]
        medium_risk = [c for c in comparisons if c.get("risk_level") == "medium"]

        if high_risk:
            overall_risk = "high"
            summary = f"Found {len(high_risk)} high-risk patents with significant similarity."
            recommendations = [
                "Conduct detailed review of high-risk patents",
                "Consider design-around strategies",
                "Consult with patent attorney",
                "Review specific claim elements for potential infringement",
                "Analyze doctrine of equivalents applicability"
            ]
        elif medium_risk:
            overall_risk = "medium"
            summary = f"Found {len(medium_risk)} medium-risk patents."
            recommendations = [
                "Monitor medium-risk patents closely",
                "Review technology roadmap for potential conflicts",
                "Consider freedom-to-operate analysis",
                "Evaluate equivalent embodiments"
            ]
        else:
            overall_risk = "low"
            summary = "No significant patent infringement risks identified."
            recommendations = [
                "Continue regular monitoring",
                "Maintain technology documentation",
                "Periodically re-evaluate patent landscape"
            ]

        return {
            "overall_risk": overall_risk,
            "summary": summary,
            "recommendations": recommendations,
            "high_risk_patents": [c.get("compared_patent") for c in high_risk],
            "medium_risk_patents": [c.get("compared_patent") for c in medium_risk]
        }

    def compare_multiple_patents(self, patent_ids: List[str]) -> Dict[str, Any]:
        if len(patent_ids) < 2:
            return {"error": "At least 2 patents required for comparison"}

        similarity_matrix = []
        patent_info = []

        for pid in patent_ids:
            claims = self.vector_db.get_patent_claims(pid)
            patent_info.append({
                "patent_id": pid,
                "claims_count": len(claims)
            })

        for i, pid1 in enumerate(patent_ids):
            row = []
            claims1 = self.vector_db.get_patent_claims(pid1)
            elements1 = {}
            for claim in claims1:
                num = claim.get("metadata", {}).get("claim_number")
                if num:
                    elements1[num] = self._extract_claim_elements(claim.get("text", ""))

            for j, pid2 in enumerate(patent_ids):
                if i == j:
                    row.append(1.0)
                else:
                    result = self._compare_patents(pid1, pid2, claims1, elements1)
                    row.append(result.get("overall_similarity", 0))
            similarity_matrix.append(row)

        avg_similarity = np.mean([similarity_matrix[i][j]
                                   for i in range(len(patent_ids))
                                   for j in range(len(patent_ids)) if i != j])

        return {
            "patents": patent_info,
            "similarity_matrix": similarity_matrix,
            "average_cross_similarity": float(avg_similarity),
            "most_similar_pair": self._find_most_similar_pair(similarity_matrix, patent_ids),
            "cluster_analysis": self._cluster_analysis(similarity_matrix, patent_ids)
        }

    def _find_most_similar_pair(self, matrix: List[List[float]],
                                 patent_ids: List[str]) -> Dict[str, Any]:
        max_sim = 0
        best_i, best_j = 0, 0

        for i in range(len(matrix)):
            for j in range(len(matrix)):
                if i != j and matrix[i][j] > max_sim:
                    max_sim = matrix[i][j]
                    best_i, best_j = i, j

        return {
            "patent1": patent_ids[best_i],
            "patent2": patent_ids[best_j],
            "similarity": float(max_sim)
        }

    def _cluster_analysis(self, matrix: List[List[float]],
                           patent_ids: List[str],
                           threshold: float = 0.6) -> Dict[str, Any]:
        clusters = []
        visited = set()

        for i in range(len(matrix)):
            if i in visited:
                continue

            cluster = [patent_ids[i]]
            visited.add(i)

            for j in range(len(matrix)):
                if j not in visited and matrix[i][j] >= threshold:
                    cluster.append(patent_ids[j])
                    visited.add(j)

            clusters.append(cluster)

        return {
            "clusters": clusters,
            "cluster_count": len(clusters),
            "threshold_used": threshold
        }
