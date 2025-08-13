# Local Data Processor - Enhanced for structured best practices data
# Processes pre-defined practice data into the required schema format

import hashlib
import logging
from datetime import datetime
from typing import List, Dict, Any
from fuzzywuzzy import fuzz
from schema_validator import create_minimal_valid_card

logger = logging.getLogger(__name__)

class LocalDataProcessor:
    def __init__(self):
        # Enhanced topic mapping for better classification
        self.topic_keywords = {
            'coordinación institucional': ['coordinación', 'articulación', 'intersectorial', 'intergubernamental', 'institucional'],
            'participación ciudadana': ['participación', 'ciudadana', 'participativo', 'consulta', 'deliberación', 'presupuesto participativo'],
            'transparencia y gobierno abierto': ['transparencia', 'gobierno abierto', 'acceso información', 'datos abiertos', 'rendición cuentas'],
            'innovación y modernización': ['innovación', 'modernización', 'digital', 'tecnología', 'laboratorio', 'experimentación'],
            'gestión por resultados': ['monitoreo', 'evaluación', 'indicadores', 'gestión por resultados', 'evidencia'],
            'desarrollo de capacidades': ['capacitación', 'fortalecimiento', 'desarrollo capacidades', 'entrenamiento'],
            'planificación estratégica': ['planificación', 'visión estratégica', 'largo plazo', 'prospectiva'],
            'eficiencia administrativa': ['simplificación', 'ventanilla única', 'procesos', 'trámites', 'eficiencia'],
            'inclusión y derechos': ['inclusión', 'bilingüe', 'intercultural', 'derechos', 'lenguas originarias'],
            'desarrollo social': ['social', 'pobreza', 'adulto mayor', 'beneficiarios', 'vulnerabilidad'],
            'servicios públicos': ['servicios', 'energía', 'agua', 'gas', 'infraestructura'],
            'compras y contrataciones': ['compras', 'contrataciones', 'adquisiciones', 'licitaciones']
        }
        
        # SDG mapping enhanced for Latin American context
        self.sdg_keywords = {
            'ODS 1 - Fin de la pobreza': ['pobreza', 'vulnerabilidad', 'focalización', 'transferencias'],
            'ODS 3 - Salud y bienestar': ['salud', 'bienestar', 'atención médica'],
            'ODS 4 - Educación de calidad': ['educación', 'educativa', 'aprendizaje', 'escolar'],
            'ODS 5 - Igualdad de género': ['género', 'mujeres', 'igualdad'],
            'ODS 6 - Agua limpia y saneamiento': ['agua', 'hídrica', 'saneamiento', 'riego'],
            'ODS 7 - Energía asequible': ['energía', 'eléctrica', 'gas natural'],
            'ODS 8 - Trabajo decente': ['empleo', 'trabajo', 'económico', 'empresas'],
            'ODS 9 - Industria e innovación': ['innovación', 'tecnología', 'infraestructura', 'industria'],
            'ODS 10 - Reducción de desigualdades': ['desigualdad', 'inclusión', 'equidad'],
            'ODS 11 - Ciudades sostenibles': ['ciudades', 'urbano', 'municipal', 'territorial'],
            'ODS 16 - Paz e instituciones': ['instituciones', 'justicia', 'transparencia', 'gobernanza'],
            'ODS 17 - Alianzas': ['alianzas', 'cooperación', 'coordinación', 'partnership']
        }
        
        # Enhanced country patterns
        self.jurisdiction_patterns = {
            'nacional': ['nacional', 'ministerio', 'gobierno nacional', 'país', 'federal', 'política nacional'],
            'regional': ['regional', 'departamental', 'provincial', 'estado', 'región'],
            'local': ['municipal', 'local', 'municipio', 'alcaldía', 'ciudad', 'comuna']
        }
    
    def create_practice_card(self, raw_data: Dict) -> Dict:
        """Convert structured practice data into a practice card"""
        try:
            # Start with minimal valid card
            card = create_minimal_valid_card(raw_data)
            
            # Enhanced mapping from structured data
            card.update({
                'id': raw_data.get('id', card['id']),
                'title': raw_data.get('title', card['title'])[:200],
                'summary': raw_data.get('summary', card['summary'])[:900],
                'url': raw_data.get('url', card['url']),
                'publisher': raw_data.get('institution', raw_data.get('source_name', card['publisher'])),
                'pub_date': raw_data.get('pub_date', card['pub_date']),
                'language': raw_data.get('language', card['language']),
                'country': raw_data.get('country', card['country'])
            })
            
            # Extract problem and solution from description if available
            description = raw_data.get('summary', '')
            if len(description) > 600:
                # Split long descriptions into problem and solution
                mid_point = len(description) // 2
                card['problem'] = description[:mid_point].strip()[:600]
                card['solution'] = description[mid_point:].strip()[:600]
            
            # Enhanced implementation details
            implementation = self._extract_implementation_from_structured_data(raw_data)
            if implementation:
                card['implementation'].update(implementation)
            
            # Use structured indicators and results
            if 'results' in raw_data and raw_data['results']:
                card['indicators'] = self._extract_indicators_from_results(raw_data['results'])
                card['results'] = self._extract_results_list(raw_data['results'])
            
            # Enhanced topic classification using target_criteria
            card['topic_tags'] = self._classify_topics_enhanced(raw_data)
            card['sdg_tags'] = self._classify_sdgs_enhanced(raw_data)
            
            # Determine jurisdiction based on institution and content
            card['jurisdiction'] = self._determine_jurisdiction_enhanced(raw_data)
            
            # Set subnational area if available
            if 'subnational_area' in raw_data:
                card['subnational_area'] = raw_data['subnational_area']
            
            # Enhanced evidence level determination
            card['evidence_level'] = self._determine_evidence_level_enhanced(raw_data)
            
            # Enhanced transferability assessment
            card['transferability'] = self._assess_transferability_enhanced(raw_data)
            
            # Extract authors if available
            if 'authors' in raw_data and raw_data['authors']:
                card['authors'] = raw_data['authors']
            
            # Enhanced license detection
            card['license'] = self._determine_license(raw_data)
            
            # Enhanced source trace
            card['source_trace'] = {
                'collected_at': raw_data.get('collected_at', datetime.now().isoformat()),
                'crawl_path': [raw_data.get('url', '')],
                'citations': [raw_data.get('url', '')]
            }
            
            # Calculate enhanced scores
            card['score'] = self._calculate_enhanced_scores(card, raw_data)
            
            return card
            
        except Exception as e:
            logger.error(f"Error creating practice card: {e}")
            return create_minimal_valid_card(raw_data)
    
    def _extract_implementation_from_structured_data(self, raw_data: Dict) -> Dict:
        """Extract implementation details from structured data"""
        implementation = {}
        
        # Use description as context
        if 'summary' in raw_data:
            implementation['context'] = raw_data['summary'][:500]
        
        # Extract steps from key lessons
        if 'key_lessons' in raw_data and raw_data['key_lessons']:
            implementation['steps'] = [lesson.strip() for lesson in raw_data['key_lessons'][:8]]
        
        # Use target criteria as resources
        if 'target_criteria' in raw_data and raw_data['target_criteria']:
            implementation['resources'] = raw_data['target_criteria'][:5]
        
        # Estimate duration based on year (simple heuristic)
        current_year = datetime.now().year
        if 'year' in raw_data:
            years_since = current_year - raw_data['year']
            if years_since <= 2:
                implementation['duration'] = "En curso"
            elif years_since <= 5:
                implementation['duration'] = f"Implementado en {raw_data['year']}"
            else:
                implementation['duration'] = f"Completado en {raw_data['year']}"
        
        return implementation
    
    def _extract_indicators_from_results(self, results_text: str) -> List[str]:
        """Extract quantitative indicators from results text"""
        import re
        
        indicators = []
        
        # Pattern for percentages
        percentage_matches = re.findall(r'(\d+%[^.]*)', results_text)
        indicators.extend([match.strip() for match in percentage_matches])
        
        # Pattern for quantities
        quantity_matches = re.findall(r'(\d+(?:,\d+)*\s+[a-záéíóúüñ]+)', results_text)
        indicators.extend([match.strip() for match in quantity_matches])
        
        # Pattern for time reductions
        time_matches = re.findall(r'(reducción.*?\d+.*?días?)', results_text, re.IGNORECASE)
        indicators.extend([match.strip() for match in time_matches])
        
        return indicators[:10]
    
    def _extract_results_list(self, results_text: str) -> List[str]:
        """Extract structured results from results text"""
        # Split by common separators and clean
        separators = ['. ', ', ', '; ']
        results = [results_text]
        
        for sep in separators:
            new_results = []
            for result in results:
                new_results.extend(result.split(sep))
            results = new_results
        
        # Clean and filter
        cleaned_results = []
        for result in results:
            cleaned = result.strip()
            if len(cleaned) > 15 and cleaned not in cleaned_results:
                cleaned_results.append(cleaned)
        
        return cleaned_results[:10]
    
    def _classify_topics_enhanced(self, raw_data: Dict) -> List[str]:
        """Enhanced topic classification using all available data"""
        text_to_analyze = ' '.join([
            raw_data.get('title', ''),
            raw_data.get('summary', ''),
            ' '.join(raw_data.get('target_criteria', [])),
            ' '.join(raw_data.get('tags', [])),
            raw_data.get('results', '')
        ]).lower()
        
        matched_topics = []
        for topic, keywords in self.topic_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_to_analyze)
            if score >= 1:
                matched_topics.append((topic, score))
        
        # Sort by score and return top matches
        matched_topics.sort(key=lambda x: x[1], reverse=True)
        return [topic for topic, score in matched_topics[:5]]
    
    def _classify_sdgs_enhanced(self, raw_data: Dict) -> List[str]:
        """Enhanced SDG classification"""
        text_to_analyze = ' '.join([
            raw_data.get('title', ''),
            raw_data.get('summary', ''),
            ' '.join(raw_data.get('target_criteria', [])),
            raw_data.get('results', '')
        ]).lower()
        
        matched_sdgs = []
        for sdg, keywords in self.sdg_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_to_analyze)
            if score >= 1:
                matched_sdgs.append((sdg, score))
        
        # Sort by score and return top matches
        matched_sdgs.sort(key=lambda x: x[1], reverse=True)
        return [sdg for sdg, score in matched_sdgs[:3]]
    
    def _determine_jurisdiction_enhanced(self, raw_data: Dict) -> str:
        """Enhanced jurisdiction determination"""
        institution = raw_data.get('institution', '').lower()
        title = raw_data.get('title', '').lower()
        
        # Check institution patterns first
        if any(keyword in institution for keyword in self.jurisdiction_patterns['nacional']):
            return "nacional"
        elif any(keyword in institution for keyword in self.jurisdiction_patterns['local']):
            return "local"
        elif any(keyword in institution for keyword in self.jurisdiction_patterns['regional']):
            return "regional"
        
        # Check title patterns
        if any(keyword in title for keyword in self.jurisdiction_patterns['nacional']):
            return "nacional"
        elif any(keyword in title for keyword in self.jurisdiction_patterns['local']):
            return "local"
        elif any(keyword in title for keyword in self.jurisdiction_patterns['regional']):
            return "regional"
        
        return "otro"
    
    def _determine_evidence_level_enhanced(self, raw_data: Dict) -> str:
        """Enhanced evidence level determination"""
        text_to_analyze = ' '.join([
            raw_data.get('title', ''),
            raw_data.get('summary', ''),
            raw_data.get('results', ''),
            raw_data.get('source_type', '')
        ]).lower()
        
        # Check for experimental evidence
        experimental_keywords = ['evaluación', 'impact', 'experimental', 'control', 'aleatorio', 'randomized']
        if any(keyword in text_to_analyze for keyword in experimental_keywords):
            return "cuasi-experimental"
        
        # Check for case study evidence
        case_study_keywords = ['caso', 'case study', 'experiencia', 'implementación']
        if any(keyword in text_to_analyze for keyword in case_study_keywords):
            return "estudio de caso"
        
        # Check source type
        if raw_data.get('source_type') == 'academic':
            return "estudio de caso"
        elif raw_data.get('source_type') == 'institutional':
            return "descriptivo"
        
        return "descriptivo"
    
    def _assess_transferability_enhanced(self, raw_data: Dict) -> str:
        """Enhanced transferability assessment"""
        # Factors that increase transferability
        high_transferability_indicators = [
            'metodología', 'sistema', 'modelo', 'plataforma', 'protocolo',
            'replicable', 'escalable', 'transferible', 'adaptable'
        ]
        
        # Factors that decrease transferability
        low_transferability_indicators = [
            'específico', 'único', 'particular', 'local específico',
            'cultural específico', 'geográfico'
        ]
        
        text_to_analyze = ' '.join([
            raw_data.get('title', ''),
            raw_data.get('summary', ''),
            ' '.join(raw_data.get('key_lessons', []))
        ]).lower()
        
        high_score = sum(1 for indicator in high_transferability_indicators if indicator in text_to_analyze)
        low_score = sum(1 for indicator in low_transferability_indicators if indicator in text_to_analyze)
        
        # Consider institutional scope
        jurisdiction = self._determine_jurisdiction_enhanced(raw_data)
        if jurisdiction == "nacional":
            high_score += 1
        elif jurisdiction == "local":
            low_score += 0.5
        
        if high_score > low_score + 1:
            return "alta"
        elif low_score > high_score:
            return "baja"
        else:
            return "media"
    
    def _determine_license(self, raw_data: Dict) -> str:
        """Determine license based on source type and institution"""
        source_type = raw_data.get('source_type', '')
        institution = raw_data.get('institution', '')
        
        if 'gobierno' in institution.lower() or 'ministerio' in institution.lower():
            return "Dominio público - Institución gubernamental"
        elif source_type == 'academic':
            return "Acceso abierto académico"
        elif source_type == 'institutional':
            return "Uso educativo y de investigación"
        else:
            return "Consultar fuente original"
    
    def _calculate_enhanced_scores(self, card: Dict, raw_data: Dict) -> Dict:
        """Calculate enhanced quality scores"""
        # Relevance score based on topic matching and search relevance
        relevance = min(raw_data.get('relevance_score', 0.5), 1.0)
        
        # Evidence score based on evidence level
        evidence_scores = {
            'experimental': 1.0,
            'cuasi-experimental': 0.9,
            'estudio de caso': 0.7,
            'revisión/síntesis': 0.8,
            'descriptivo': 0.5
        }
        evidence = evidence_scores.get(card['evidence_level'], 0.5)
        
        # Freshness score based on year
        current_year = datetime.now().year
        year = raw_data.get('year', current_year - 10)
        years_old = current_year - year
        freshness = max(0.3, 1.0 - (years_old * 0.05))  # Decay 5% per year, minimum 30%
        
        # Completeness score based on available fields
        available_fields = sum([
            1 if card.get('problem') else 0,
            1 if card.get('solution') else 0,
            1 if len(card.get('implementation', {}).get('steps', [])) > 0 else 0,
            1 if len(card.get('indicators', [])) > 0 else 0,
            1 if len(card.get('results', [])) > 0 else 0,
            1 if len(card.get('topic_tags', [])) > 0 else 0,
            1 if card.get('country') != 'Sin especificar' else 0,
            1 if raw_data.get('key_lessons') and len(raw_data['key_lessons']) > 0 else 0
        ])
        completeness = available_fields / 8.0
        
        # Calculate overall score
        overall = (0.35 * relevance + 0.3 * evidence + 0.2 * freshness + 0.15 * completeness)
        
        return {
            'relevance': round(relevance, 2),
            'evidence': round(evidence, 2),
            'freshness': round(freshness, 2),
            'completeness': round(completeness, 2),
            'overall': round(overall, 2)
        }
    
    def deduplicate_cards(self, cards: List[Dict]) -> List[Dict]:
        """Remove duplicate practice cards using fuzzy matching"""
        if len(cards) <= 1:
            return cards
        
        unique_cards = []
        seen_titles = []
        
        for card in cards:
            title = card.get('title', '')
            publisher = card.get('publisher', '')
            
            # Check for duplicates using fuzzy matching
            is_duplicate = False
            for seen_title, seen_publisher in seen_titles:
                title_similarity = fuzz.ratio(title.lower(), seen_title.lower())
                publisher_similarity = fuzz.ratio(publisher.lower(), seen_publisher.lower())
                
                # Consider duplicate if high title similarity and same publisher
                if title_similarity > 85 and publisher_similarity > 70:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_cards.append(card)
                seen_titles.append((title, publisher))
        
        return unique_cards