import re
from typing import List, Dict, Any, Optional
from collections import defaultdict

class ClaimExtractor:
    def __init__(self):
        self.independent_indicators = [
            r'^[A-Z][^.]*\.\s*$',
            r'(?:a|an|the)\s+(?:method|apparatus|system|device|composition)\s+',
            r'comprising:\s*$',
            r'consisting\s+of\s*:',
        ]
        
        self.dependent_indicators = [
            r'claim\s+(?:any\s+)?(?:one\s+of\s+)?(?:the\s+)?(?:preceding|foregoing|above|prior)\s+claim',
            r'as\s+(?:claimed|set\s+forth|described)\s+in\s+(?:any\s+)?(?:the\s+)?claim',
            r'according\s+to\s+(?:any\s+)?(?:the\s+)?claim',
            r'the\s+(?:method|apparatus|system|device)\s+(?:of|according\s+to|as\s+claimed\s+in)\s+claim',
            r'of\s+claim\s+\d+',
            r'wherein\s+(?:said|the)\s+(?:method|apparatus|system|device)\s+(?:further|additionally)\s+comprises',
        ]
        
        self.dependency_patterns = [
            r'claim\s+(\d+)',
            r'claims?\s+(\d+)\s*(?:to|through|-|and)\s*(\d+)',
            r'any\s+(?:one\s+of\s+)?claims?\s+(\d+)\s*(?:to|through|-)\s*(\d+)',
            r'either\s+of\s+claims?\s+(\d+)\s+or\s+(\d+)',
            r'one\s+of\s+claims?\s+(\d+)\s+to\s+(\d+)',
        ]

    def extract_claims(self, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        claims_text = parsed_data.get("sections", {}).get("claims", "")
        if not claims_text or len(claims_text.strip()) < 100:
            claims_text = parsed_data.get("full_text", "")

        claims = self._parse_claims(claims_text)
        claims = self._build_hierarchy(claims)
        claims = self._validate_and_correct(claims)

        return {
            "patent_number": parsed_data.get("patent_number", ""),
            "filename": parsed_data.get("filename", ""),
            "total_claims": len(claims),
            "independent_claims": [c for c in claims if c.get("is_independent", False)],
            "dependent_claims": [c for c in claims if not c.get("is_independent", False)],
            "all_claims": claims,
            "core_claims": self._identify_core_claims(claims),
            "claim_hierarchy": self._build_hierarchy_tree(claims)
        }

    def _parse_claims(self, claims_text: str) -> List[Dict[str, Any]]:
        claims = []
        
        normalized_text = self._normalize_text(claims_text)
        
        raw_claims = self._split_claims(normalized_text)
        
        for idx, raw_claim in enumerate(raw_claims, 1):
            claim_num, claim_text = self._extract_claim_number_and_text(raw_claim, idx)
            
            if not claim_text or len(claim_text.strip()) < 10:
                continue

            is_independent = self._classify_claim_type(claim_text)
            dependencies = self._extract_dependencies(claim_text, claim_num) if not is_independent else []
            
            key_elements = self._extract_key_elements(claim_text)
            technical_field = self._identify_technical_field(claim_text)
            claim_type = self._identify_claim_type(claim_text)

            claims.append({
                "claim_number": claim_num,
                "text": claim_text.strip(),
                "is_independent": is_independent,
                "dependencies": dependencies,
                "key_elements": key_elements,
                "technical_field": technical_field,
                "claim_type": claim_type,
                "length": len(claim_text.strip()),
                "raw_text": raw_claim
            })

        if not claims:
            claims = self._fallback_parse(normalized_text)

        return sorted(claims, key=lambda x: x["claim_number"])

    def _normalize_text(self, text: str) -> str:
        text = re.sub(r'\r\n', '\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r'-\n([a-z])', r'\1', text)
        return text

    def _split_claims(self, text: str) -> List[str]:
        claims = []
        lines = text.split('\n')
        current_claim = []
        in_claim = False
        
        claim_start_pattern = re.compile(r'^\s*(\d+)\s*[.)]\s*[A-Z]')
        
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            
            match = claim_start_pattern.match(stripped)
            if match:
                if current_claim:
                    claims.append(' '.join(current_claim))
                current_claim = [stripped]
                in_claim = True
            elif in_claim and stripped:
                current_claim.append(stripped)
        
        if current_claim:
            claims.append(' '.join(current_claim))
        
        if len(claims) < 2:
            claims = self._alternative_split(text)
            
        return claims

    def _alternative_split(self, text: str) -> List[str]:
        pattern = r'(?:^|\n)\s*(\d+)\s*[.)]\s*([A-Z].*?)(?=\n\s*\d+\s*[.)]\s*[A-Z]|\Z)'
        matches = re.findall(pattern, text, re.DOTALL)
        return [f"{num}. {text_part.strip()}" for num, text_part in matches]

    def _extract_claim_number_and_text(self, raw_claim: str, fallback_num: int) -> tuple:
        num_match = re.match(r'^\s*(\d+)\s*[.)]\s*(.*)', raw_claim, re.DOTALL)
        if num_match:
            claim_num = int(num_match.group(1))
            claim_text = num_match.group(2).strip()
        else:
            claim_num = fallback_num
            claim_text = raw_claim.strip()
            
        claim_text = re.sub(r'^\d+\s*[.)]\s*', '', claim_text)
        return claim_num, claim_text

    def _classify_claim_type(self, claim_text: str) -> bool:
        text_lower = claim_text.lower()
        
        for pattern in self.dependent_indicators:
            if re.search(pattern, text_lower):
                return False
        
        if re.search(r'claim\s+\d+', text_lower):
            context_window = text_lower[max(0, text_lower.find('claim') - 50:text_lower.find('claim') + 50]
            if not re.search(r'(?:according\s+to|as\s+claimed|of|in\s+accordance\s+with)\s+(?:the\s+)?(?:said|above|preceding|foregoing)\s+(?:method|apparatus|system|device)', context_window):
                return False
                
        preamble_end = self._extract_preamble(claim_text)
        if preamble_end and len(preamble_end) > 0:
            if re.search(r'(?:a|an|the)\s+(?:method|apparatus|system|device|composition|process)\b', preamble_end):
                body_start = len(preamble_end)
                if body_start < len(claim_text) - 100:
                    return True
                    
        return not bool(re.search(r'claim\s+(?:any\s+)?(?:the\s+)?(?:preceding|above|prior)\s+claim', text_lower))

    def _extract_preamble(self, claim_text: str) -> Optional[str]:
        transitions = [
            r'\s*(?:comprising|comprises|including|includes)\s*[,:]',
            r'\s*(?:wherein\s+the\s+(?:method|apparatus|system|device))',
        ]
        
        for pattern in transitions:
            match = re.search(pattern, claim_text, re.IGNORECASE)
            if match:
                return claim_text[:match.start()]
        return None

    def _extract_dependencies(self, claim_text: str, current_claim_num: int) -> List[int]:
        deps = set()
        text_lower = claim_text.lower()

        for pattern in self.dependency_patterns:
            matches = re.findall(pattern, text_lower)
            for match in matches:
                if isinstance(match, tuple):
                    if len(match) == 2 and match[0] and match[1]:
                        try:
                            start = int(match[0])
                            end = int(match[1])
                            if start < end and end < current_claim_num:
                                deps.update(range(start, end + 1))
                        except (ValueError, TypeError):
                            pass
                    elif match[0]:
                        try:
                            num = int(match[0])
                            if num < current_claim_num:
                                deps.add(num)
                        except (ValueError, TypeError):
                            pass
                elif match:
                    try:
                        num = int(match)
                        if num < current_claim_num:
                            deps.add(num)
                    except (ValueError, TypeError):
                        pass

        single_any = re.findall(r'claim\s+(\d+)', text_lower)
        for num_str in single_any:
            try:
                num = int(num_str)
                if num < current_claim_num:
                    deps.add(num)
            except (ValueError, TypeError):
                pass

        return sorted(list(deps))

    def _build_hierarchy(self, claims: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        claim_map = {c["claim_number"]: c for c in claims}
        
        for claim in claims:
            if not claim["is_independent"]:
                valid_deps = []
                for dep_num in claim["dependencies"]:
                    if dep_num in claim_map and dep_num < claim["claim_number"]:
                        valid_deps.append(dep_num)
                
                claim["dependencies"] = valid_deps
                
                if not valid_deps and claim["claim_number"] > 1:
                    for prev_num in range(claim["claim_number"] - 1, 0, -1):
                        if prev_num in claim_map:
                            if claim_map[prev_num]["is_independent"]:
                                claim["dependencies"] = [prev_num]
                                break
                            elif not claim_map[prev_num]["dependencies"]:
                                claim["dependencies"] = [prev_num]
                                break
                
                depth = 0
                visited = set()
                queue = list(claim["dependencies"][:]) if claim["dependencies"] else []
                while queue:
                    current = queue.pop(0)
                    if current not in visited:
                        visited.add(current)
                        depth += 1
                        if current in claim_map:
                            queue.extend(claim_map[current]["dependencies"])
                claim["dependency_depth"] = depth

        return claims

    def _validate_and_correct(self, claims: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not claims:
            return claims

        expected_num = set(range(1, len(claims) + 1))
        actual_nums = {c["claim_number"] for c in claims}
        
        if expected_num != actual_nums:
            claims = self._renumber_claims(claims)

        for i, claim in enumerate(claims):
            if claim["is_independent"] and claim["dependencies"]:
                has_dep_ref = any(re.search(r'claim\s+\d+', claim["text"].lower())
                if not has_dep_ref:
                    claim["dependencies"] = []
                else:
                    claim["is_independent"] = False
            
            if not claim["is_independent"] and not claim["dependencies"] and i > 0:
                has_dep_ref = any(re.search(p, claim["text"].lower()) for p in self.dependent_indicators)
                if not has_dep_ref:
                    claim["is_independent"] = True

        return claims

    def _renumber_claims(self, claims: List[Dict[str, Any]]) -> List[Dict[str, Any]]]:
        sorted_claims = sorted(claims, key=lambda x: x["claim_number"])
        for i, claim in enumerate(sorted_claims, 1):
            old_num = claim["claim_number"]
            claim["claim_number"] = i
            
            dep_map = {old: i for i, c in enumerate(sorted_claims, 1)}
            
            for claim in sorted_claims:
                claim["dependencies"] = [dep_map.get(d, d) for d in claim["dependencies"] if d in dep_map]
            
        return sorted_claims

    def _build_hierarchy_tree(self, claims: List[Dict[str, Any]]) -> Dict[str, Any]]:
        if not claims:
            return {}

        tree = defaultdict(list)
        roots = []
        
        for claim in claims:
            if claim["is_independent"]:
                roots.append(claim["claim_number"])
            else:
                for dep in claim["dependencies"][:1]:
                    tree[dep].append(claim["claim_number"])

        def build_tree(node_num: int) -> Dict[str, Any]]:
            return {
                "claim_number": node_num,
                "children": [build_tree(child) for child in tree.get(node_num, [])]
            }

        return {
            "independent_claims": [build_tree(root) for root in roots],
            "total_independent": len(roots),
            "total_dependent": len([c for c in claims if not c["is_independent"]])
        }

    def _extract_key_elements(self, claim_text: str) -> List[str]]:
        elements = []

        method_pattern = r'(?:a\s+)?(method|process)\s+(?:for|of)\s+(\w+(?:\s+\w+){0,5})'
        apparatus_pattern = r'(?:a|an)\s+(\w+(?:\s+\w+){0,5})\s*(?:apparatus|system|device|composition)
        step_pattern = r'(?:comprising|including)\s*:\s*([^.]+)'
        noun_phrases = re.findall(r'\b(?:[A-Z][a-z]+\s+){1,3}[A-Z][a-z]+\b', claim_text)

        method_match = re.search(method_pattern, claim_text, re.IGNORECASE)
        if method_match:
            elements.append(f"{method_match.group(1)}: {method_match.group(2)}')

        apparatus_match = re.search(apparatus_pattern, claim_text, re.IGNORECASE)
        if apparatus_match:
            elements.append(f"{apparatus_match.group(1)} {apparatus_match.group(2)}')

        step_match = re.search(step_pattern, claim_text, re.IGNORECASE)
        if step_match:
            steps = re.findall(r'\b(?:[A-Z][a-z]+\s+){1,2}[A-Z][a-z]+\b', step_match.group(1))
            elements.extend(steps[:5])

        elements.extend(noun_phrases[:5])

        return list(set([e.strip() for e in elements if e.strip() and len(e.strip()) > 3]))

    def _identify_claim_type(self, claim_text: str) -> str:
        text_lower = claim_text.lower()
        
        if re.search(r'\b(method|process)\b', text_lower):
            return "method"
        elif re.search(r'\b(apparatus|system|device|apparatus)\b', text_lower):
            return "apparatus"
        elif re.search(r'\b(composition|compound|formulation)\b', text_lower):
            return "composition"
        elif re.search(r'\b(kit|article|product)\b', text_lower):
            return "article_of_manufacture"
        else:
            return "unknown"

    def _identify_technical_field(self, claim_text: str) -> str:
        fields = {
            "software": ["computer", "software", "algorithm", "database", "network", "server", "processor", "memory", "module", "interface", "application", "program", "code"],
            "electronics": ["circuit", "transistor", "chip", "semiconductor", "voltage", "current", "electrode", "signal", "sensor", "display"],
            "mechanical": ["mechanism", "gear", "shaft", "bearing", "motor", "piston", "valve", "spring", "lever", "pump"],
            "chemical": ["compound", "composition", "molecule", "polymer", "catalyst", "reaction", "solvent", "reagent"],
            "biotechnology": ["gene", "protein", "cell", "dna", "rna", "antibody", "peptide", "enzyme", "nucleic", "amino"],
            "telecom": ["wireless", "signal", "antenna", "frequency", "bandwidth", "protocol", "transmit", "receive"],
        }

        field_scores = {}
        text_lower = claim_text.lower()
        for field, keywords in fields.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                field_scores[field] = score

        if field_scores:
            return max(field_scores, key=field_scores.get)

        return "general"

    def _identify_core_claims(self, claims: List[Dict[str, Any]]) -> List[Dict[str, Any]]]:
        if not claims:
            return []

        independent_claims = [c for c in claims if c.get("is_independent", False)]

        scored = []
        for claim in independent_claims:
            score = 0
            score += len(claim.get("key_elements", [])) * 2
            score += claim.get("length", 0) / 100
            score += len([c for c in claims if claim["claim_number"] in c.get("dependencies", []])) * 3
            
            scored.append((score, claim))

        sorted_claims = sorted(scored, key=lambda x: x[0], reverse=True)
        return [claim for score, claim in sorted_claims[:min(3, len(sorted_claims))]])

    def _fallback_parse(self, text: str) -> List[Dict[str, Any]]:
        claims = []
        lines = text.split('\n')
        current_claim_num = None
        current_claim_text = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue

            num_match = re.match(r'^(\d+)\s*[.)]\s*(.*)', stripped)
            if num_match:
                if current_claim_num is not None and current_claim_text:
                    full_text = ' '.join(current_claim_text).strip()
                    if len(full_text) > 20:
                        is_ind = self._classify_claim_type(full_text)
                        claims.append({
                            "claim_number": current_claim_num,
                            "text": full_text,
                            "is_independent": is_ind,
                            "dependencies": self._extract_dependencies(full_text, current_claim_num) if not is_ind else [],
                            "key_elements": self._extract_key_elements(full_text),
                            "technical_field": self._identify_technical_field(full_text),
                            "claim_type": self._identify_claim_type(full_text),
                            "length": len(full_text)
                        })

                current_claim_num = int(num_match.group(1))
                current_claim_text = [num_match.group(2)]
            elif current_claim_num is not None:
                current_claim_text.append(stripped)

        if current_claim_num is not None and current_claim_text:
            full_text = ' '.join(current_claim_text).strip()
            if len(full_text) > 20:
                is_ind = self._classify_claim_type(full_text)
                claims.append({
                    "claim_number": current_claim_num,
                    "text": full_text,
                    "is_independent": is_ind,
                    "dependencies": self._extract_dependencies(full_text, current_claim_num) if not is_ind else [],
                    "key_elements": self._extract_key_elements(full_text),
                    "technical_field": self._identify_technical_field(full_text),
                    "claim_type": self._identify_claim_type(full_text),
                    "length": len(full_text)
                })

        return claims
