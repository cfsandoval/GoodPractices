import re
import hashlib
from datetime import datetime, timedelta
from fuzzywuzzy import fuzz
import logging
from schema_validator import create_minimal_valid_card

logger = logging.getLogger(__name__)

class DataProcessor:
    def __init__(self):
        self.topic_keywords = {
            'planificación territorial': ['planificación', 'territorial', 'ordenamiento', 'planeación', 'territorio'],
            'desarrollo regional': ['desarrollo', 'regional', 'local', 'descentralización'],
            'participación ciudadana': ['participación', 'ciudadana', 'participativo', 'consulta', 'deliberación'],
            'gestión pública': ['gestión', 'pública', 'administración', 'gobierno', 'institucional'],
            'transparencia': ['transparencia', 'rendición', 'cuentas', 'accountability', 'apertura'],
            'innovación pública': ['innovación', 'digital', 'tecnología', 'modernización', 'transformación'],
            'cambio climático': ['cambio', 'climático', 'adaptación', 'mitigación', 'resiliencia', 'sostenibilidad'],
            'vivienda': ['vivienda', 'habitación', 'hábitat', 'urbanización'],
            'movilidad': ['movilidad', 'transporte', 'tránsito', 'accesibilidad'],
            'agua y saneamiento': ['agua', 'saneamiento', 'alcantarillado', 'hidráulica'],
            'residuos': ['residuos', 'basura', 'desechos', 'reciclaje', 'economía circular'],
            'gobernanza anticipatoria': ['prospectiva', 'anticipación', 'foresight', 'escenarios']
        }
        
        self.sdg_keywords = {
            'ODS 1': ['pobreza', 'poverty'],
            'ODS 3': ['salud', 'health'],
            'ODS 4': ['educación', 'education'],
            'ODS 5': ['género', 'mujeres', 'gender'],
            'ODS 6': ['agua', 'water'],
            'ODS 7': ['energía', 'energy'],
            'ODS 8': ['empleo', 'trabajo', 'employment'],
            'ODS 9': ['infraestructura', 'innovación'],
            'ODS 10': ['desigualdad', 'inequality'],
            'ODS 11': ['ciudades', 'urbano', 'cities'],
            'ODS 12': ['consumo', 'producción'],
            'ODS 13': ['clima', 'climate'],
            'ODS 16': ['justicia', 'paz', 'instituciones'],
            'ODS 17': ['alianzas', 'partnerships']
        }
        
        self.country_patterns = {
            'Argentina': ['argentina', 'buenos aires', 'córdoba', 'mendoza'],
            'Brasil': ['brasil', 'brazil', 'são paulo', 'rio de janeiro'],
            'Chile': ['chile', 'santiago', 'valparaíso'],
            'Colombia': ['colombia', 'bogotá', 'medellín', 'cali'],
            'México': ['méxico', 'mexico', 'ciudad de méxico', 'guadalajara'],
            'Perú': ['perú', 'peru', 'lima', 'cusco'],
            'Uruguay': ['uruguay', 'montevideo'],
            'Ecuador': ['ecuador', 'quito', 'guayaquil'],
            'Bolivia': ['bolivia', 'la paz', 'santa cruz'],
            'Paraguay': ['paraguay', 'asunción'],
            'Venezuela': ['venezuela', 'caracas'],
            'Costa Rica': ['costa rica', 'san josé'],
            'Guatemala': ['guatemala'],
            'Honduras': ['honduras', 'tegucigalpa'],
            'El Salvador': ['el salvador', 'san salvador'],
            'Nicaragua': ['nicaragua', 'managua'],
            'Panamá': ['panamá', 'panama'],
            'República Dominicana': ['dominicana', 'santo domingo'],
            'España': ['españa', 'spain', 'madrid', 'barcelona'],
            'Portugal': ['portugal', 'lisboa', 'porto']
        }
    
    def create_practice_card(self, raw_data):
        """Convert raw scraped data into a structured practice card"""
        try:
            # Start with minimal valid card
            card = create_minimal_valid_card(raw_data)
            
            # Enhance with extracted data
            content = raw_data.get('content', '')
            
            # Extract additional fields from content
            problem, solution = self.extract_problem_solution(content)
            implementation = self.extract_implementation_details(content)
            indicators = self.extract_indicators(content)
            results = self.extract_results(content)
            
            # Update card with enhanced data
            if problem:
                card['problem'] = problem[:600]
            if solution:
                card['solution'] = solution[:600]
            
            if implementation:
                card['implementation'].update(implementation)
            
            if indicators:
                card['indicators'] = indicators[:10]  # Limit to 10 indicators
            
            if results:
                card['results'] = results[:10]  # Limit to 10 results
            
            # Classify and tag
            card['topic_tags'] = self.classify_topics(content + ' ' + card['title'] + ' ' + card['summary'])
            card['sdg_tags'] = self.classify_sdgs(content + ' ' + card['title'] + ' ' + card['summary'])
            
            # Determine jurisdiction and country
            card['jurisdiction'] = self.determine_jurisdiction(content)
            country, subnational = self.extract_location(content)
            if country:
                card['country'] = country
            if subnational:
                card['subnational_area'] = subnational
            
            # Determine evidence level
            card['evidence_level'] = self.determine_evidence_level(content)
            
            # Assess transferability
            card['transferability'] = self.assess_transferability(content)
            
            # Calculate scores
            card['score'] = self.calculate_scores(card, raw_data)
            
            # Extract additional metadata
            authors = self.extract_authors(content)
            if authors:
                card['authors'] = authors
                
            license_info = self.extract_license(content)
            if license_info:
                card['license'] = license_info
                
            return card
            
        except Exception as e:
            logger.error(f"Error creating practice card: {e}")
            # Return minimal card on error
            return create_minimal_valid_card(raw_data)
    
    def extract_problem_solution(self, content):
        """Extract problem and solution descriptions"""
        # Look for sections that might contain problem/solution
        problem_patterns = [
            r'(?:problema|desafío|reto|challenge|issue)[\s\S]{0,50}?[:\-\.]\s*([^\n]{50,400})',
            r'(?:antecedentes|background|contexto)[\s\S]{0,50}?[:\-\.]\s*([^\n]{50,400})'
        ]
        
        solution_patterns = [
            r'(?:solución|propuesta|approach|methodology|metodología)[\s\S]{0,50}?[:\-\.]\s*([^\n]{50,400})',
            r'(?:implementación|implementation|desarrollo)[\s\S]{0,50}?[:\-\.]\s*([^\n]{50,400})'
        ]
        
        problem = None
        solution = None
        
        for pattern in problem_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                problem = match.group(1).strip()
                break
        
        for pattern in solution_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                solution = match.group(1).strip()
                break
        
        return problem, solution
    
    def extract_implementation_details(self, content):
        """Extract implementation context, steps, resources, and duration"""
        implementation = {}
        
        # Extract context
        context_patterns = [
            r'(?:contexto|context|marco)[\s\S]{0,50}?[:\-\.]\s*([^\n]{30,300})',
            r'(?:alcance|scope|ámbito)[\s\S]{0,50}?[:\-\.]\s*([^\n]{30,300})'
        ]
        
        for pattern in context_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                implementation['context'] = match.group(1).strip()[:500]
                break
        
        # Extract steps (look for numbered lists or bullet points)
        steps_pattern = r'(?:\d+[\.\)]\s*|[\-\*]\s*)([^\n]{20,200})'
        steps_matches = re.findall(steps_pattern, content)
        if steps_matches:
            implementation['steps'] = [step.strip() for step in steps_matches[:8]]
        
        # Extract resources
        resource_patterns = [
            r'(?:recursos|resources|presupuesto|budget)[\s\S]{0,100}?[:\-\.]\s*([^\n]{20,200})',
            r'(?:financiamiento|funding|inversión)[\s\S]{0,100}?[:\-\.]\s*([^\n]{20,200})'
        ]
        
        resources = []
        for pattern in resource_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            resources.extend(matches)
        
        if resources:
            implementation['resources'] = [r.strip() for r in resources[:5]]
        
        # Extract duration
        duration_pattern = r'(?:duración|duration|plazo|timeframe)[\s\S]{0,50}?[:\-\.]\s*([^\n]{10,100})'
        duration_match = re.search(duration_pattern, content, re.IGNORECASE)
        if duration_match:
            implementation['duration'] = duration_match.group(1).strip()
        
        return implementation
    
    def extract_indicators(self, content):
        """Extract performance indicators"""
        indicator_patterns = [
            r'(?:indicador|indicator|métrica|metric)[\s\S]{0,50}?[:\-\.]\s*([^\n]{15,150})',
            r'(?:medición|measurement|evaluación|evaluation)[\s\S]{0,50}?[:\-\.]\s*([^\n]{15,150})',
            r'(\d+%\s*[^\n]{10,100})',  # Percentage-based indicators
            r'(\d+\s*(?:personas|usuarios|beneficiarios|cases)[^\n]{10,100})'  # Quantity-based indicators
        ]
        
        indicators = []
        for pattern in indicator_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            indicators.extend(matches)
        
        # Clean and deduplicate
        cleaned_indicators = []
        for indicator in indicators:
            cleaned = indicator.strip()
            if len(cleaned) > 10 and cleaned not in cleaned_indicators:
                cleaned_indicators.append(cleaned)
        
        return cleaned_indicators[:10]
    
    def extract_results(self, content):
        """Extract results and outcomes"""
        result_patterns = [
            r'(?:resultado|result|outcome|impacto|impact)[\s\S]{0,50}?[:\-\.]\s*([^\n]{20,200})',
            r'(?:logro|achievement|beneficio|benefit)[\s\S]{0,50}?[:\-\.]\s*([^\n]{20,200})',
            r'(?:se\s+(?:logró|alcanzó|obtuvo|redujo|aumentó)|achieved|reduced|increased)[\s\S]{0,20}?([^\n]{20,200})',
            r'(\d+%\s*(?:reducción|aumento|mejora|improvement|reduction)[^\n]{10,150})'
        ]
        
        results = []
        for pattern in result_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            results.extend(matches)
        
        # Clean and deduplicate
        cleaned_results = []
        for result in results:
            cleaned = result.strip()
            if len(cleaned) > 15 and cleaned not in cleaned_results:
                cleaned_results.append(cleaned)
        
        return cleaned_results[:10]
    
    def classify_topics(self, text):
        """Classify content into topic categories"""
        text_lower = text.lower()
        matched_topics = []
        
        for topic, keywords in self.topic_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            if score >= 1:  # At least one keyword match
                matched_topics.append((topic, score))
        
        # Sort by score and return top matches
        matched_topics.sort(key=lambda x: x[1], reverse=True)
        return [topic for topic, score in matched_topics[:5]]
    
    def classify_sdgs(self, text):
        """Classify content into SDG categories"""
        text_lower = text.lower()
        matched_sdgs = []
        
        for sdg, keywords in self.sdg_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            if score >= 1:
                matched_sdgs.append((sdg, score))
        
        # Sort by score and return top matches
        matched_sdgs.sort(key=lambda x: x[1], reverse=True)
        return [sdg for sdg, score in matched_sdgs[:3]]
    
    def determine_jurisdiction(self, content):
        """Determine jurisdiction level"""
        content_lower = content.lower()
        
        # Keywords for different jurisdiction levels
        national_keywords = ['nacional', 'país', 'federal', 'gobierno nacional', 'ministerio']
        regional_keywords = ['regional', 'estado', 'provincia', 'departamento', 'comunidad autónoma']
        local_keywords = ['municipal', 'local', 'ciudad', 'municipio', 'alcaldía', 'concejo']
        
        national_score = sum(1 for keyword in national_keywords if keyword in content_lower)
        regional_score = sum(1 for keyword in regional_keywords if keyword in content_lower)
        local_score = sum(1 for keyword in local_keywords if keyword in content_lower)
        
        max_score = max(national_score, regional_score, local_score)
        
        if max_score == 0:
            return "otro"
        elif max_score == national_score:
            return "nacional"
        elif max_score == regional_score:
            return "regional"
        else:
            return "local"
    
    def extract_location(self, content):
        """Extract country and subnational location"""
        content_lower = content.lower()
        
        country = None
        subnational = None
        
        # Find country
        for country_name, patterns in self.country_patterns.items():
            for pattern in patterns:
                if pattern in content_lower:
                    country = country_name
                    break
            if country:
                break
        
        # Extract subnational areas (cities, states, provinces)
        subnational_patterns = [
            r'(?:ciudad|city|municipio|municipality)\s+(?:de\s+)?([A-Z][a-záéíóúüñ\s]+)',
            r'(?:provincia|province|estado|state)\s+(?:de\s+)?([A-Z][a-záéíóúüñ\s]+)',
            r'(?:departamento|department)\s+(?:de\s+)?([A-Z][a-záéíóúüñ\s]+)'
        ]
        
        for pattern in subnational_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                subnational = match.group(1).strip()
                break
        
        return country, subnational
    
    def determine_evidence_level(self, content):
        """Determine evidence level based on content analysis"""
        content_lower = content.lower()
        
        # Keywords for different evidence levels
        experimental_keywords = ['experimento', 'control', 'aleatorio', 'randomized', 'experimental']
        quasi_experimental_keywords = ['cuasi-experimental', 'quasi-experimental', 'before-after', 'antes-después']
        case_study_keywords = ['caso', 'case study', 'estudio de caso', 'experiencia']
        review_keywords = ['revisión', 'review', 'síntesis', 'systematic review', 'meta-análisis']
        
        if any(keyword in content_lower for keyword in experimental_keywords):
            return "experimental"
        elif any(keyword in content_lower for keyword in quasi_experimental_keywords):
            return "cuasi-experimental"
        elif any(keyword in content_lower for keyword in review_keywords):
            return "revisión/síntesis"
        elif any(keyword in content_lower for keyword in case_study_keywords):
            return "estudio de caso"
        else:
            return "descriptivo"
    
    def assess_transferability(self, content):
        """Assess transferability potential"""
        content_lower = content.lower()
        
        # High transferability indicators
        high_indicators = ['replicable', 'escalable', 'adaptable', 'transferible', 'modelo', 'framework']
        # Low transferability indicators
        low_indicators = ['específico', 'único', 'particular', 'contextual', 'local specific']
        
        high_score = sum(1 for indicator in high_indicators if indicator in content_lower)
        low_score = sum(1 for indicator in low_indicators if indicator in content_lower)
        
        if high_score > low_score and high_score > 0:
            return "alta"
        elif low_score > high_score and low_score > 0:
            return "baja"
        else:
            return "media"
    
    def extract_authors(self, content):
        """Extract author information"""
        # Common author patterns
        author_patterns = [
            r'(?:autor|author|autores|authors)[\s:]+([^\n]{10,200})',
            r'(?:por|by)[\s:]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)'
        ]
        
        authors = []
        for pattern in author_patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                if isinstance(match, tuple):
                    authors.extend(match)
                else:
                    authors.append(match)
        
        # Clean and validate authors
        cleaned_authors = []
        for author in authors[:5]:  # Limit to 5 authors
            cleaned = author.strip()
            if len(cleaned) > 2 and len(cleaned) < 50:
                cleaned_authors.append(cleaned)
        
        return cleaned_authors
    
    def extract_license(self, content):
        """Extract license information"""
        license_patterns = [
            r'(?:licencia|license)[\s:]+([^\n]{10,100})',
            r'(Creative Commons[^\n]{0,50})',
            r'(CC[- ]BY[^\n]{0,30})',
            r'(?:copyright|©)[\s]+([^\n]{10,100})'
        ]
        
        for pattern in license_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return "No especificada"
    
    def calculate_scores(self, card, raw_data):
        """Calculate quality scores for the practice card"""
        # Relevance score (based on topic matching and language)
        relevance = 0.5  # Base score
        if card['topic_tags']:
            relevance += 0.3  # Bonus for topic classification
        if card['language'] in ['es', 'pt', 'en']:
            relevance += 0.2  # Bonus for target languages
        
        # Evidence score (based on evidence level and indicators)
        evidence_map = {
            'experimental': 1.0,
            'cuasi-experimental': 0.8,
            'revisión/síntesis': 0.7,
            'estudio de caso': 0.6,
            'descriptivo': 0.4
        }
        evidence = evidence_map.get(card['evidence_level'], 0.4)
        if card['indicators'] and len(card['indicators']) > 1:
            evidence += 0.1  # Bonus for multiple indicators
        
        # Freshness score (based on publication date)
        try:
            pub_date = datetime.strptime(card['pub_date'], '%Y-%m-%d')
            years_old = (datetime.now() - pub_date).days / 365.25
            
            if years_old <= 1:
                freshness = 1.0
            elif years_old <= 3:
                freshness = 0.8
            elif years_old <= 5:
                freshness = 0.6
            elif years_old <= 10:
                freshness = 0.4
            else:
                freshness = 0.2
        except:
            freshness = 0.5  # Default if date parsing fails
        
        # Completeness score (based on filled fields)
        total_fields = 0
        filled_fields = 0
        
        for field, value in card.items():
            total_fields += 1
            if value and value != "No especificado" and value != "Sin especificar":
                if isinstance(value, list) and len(value) > 0:
                    filled_fields += 1
                elif isinstance(value, dict) and any(value.values()):
                    filled_fields += 1
                elif isinstance(value, str) and len(value.strip()) > 0:
                    filled_fields += 1
                elif isinstance(value, (int, float)):
                    filled_fields += 1
        
        completeness = filled_fields / total_fields if total_fields > 0 else 0
        
        # Overall score (weighted average)
        overall = (0.35 * relevance + 0.3 * evidence + 0.2 * freshness + 0.15 * completeness)
        
        # Ensure scores are within bounds
        scores = {
            'relevance': min(max(relevance, 0), 1),
            'evidence': min(max(evidence, 0), 1),
            'freshness': min(max(freshness, 0), 1),
            'completeness': min(max(completeness, 0), 1),
            'overall': min(max(overall, 0), 1)
        }
        
        return scores
    
    def deduplicate_cards(self, cards):
        """Remove duplicate practice cards using fuzzy matching"""
        if not cards:
            return cards
        
        unique_cards = []
        seen_hashes = set()
        
        for card in cards:
            # Create a normalized comparison string
            comparison_string = f"{card.get('title', '')} {card.get('publisher', '')} {card.get('pub_date', '')}"
            comparison_hash = hashlib.md5(comparison_string.lower().encode()).hexdigest()
            
            # Check if we've seen an exact match
            if comparison_hash in seen_hashes:
                continue
            
            # Check for fuzzy matches with existing cards
            is_duplicate = False
            for existing_card in unique_cards:
                existing_comparison = f"{existing_card.get('title', '')} {existing_card.get('publisher', '')} {existing_card.get('pub_date', '')}"
                
                # Use fuzzy string matching
                similarity = fuzz.ratio(comparison_string.lower(), existing_comparison.lower())
                
                if similarity > 85:  # 85% similarity threshold
                    # Keep the card with higher overall score
                    if card['score']['overall'] > existing_card['score']['overall']:
                        # Replace existing card
                        unique_cards.remove(existing_card)
                        unique_cards.append(card)
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_cards.append(card)
                seen_hashes.add(comparison_hash)
        
        return unique_cards
