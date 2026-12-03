# CranioZ Tool Catalog
## Initial Tool List

**Status:** Draft Catalog  
**Scope:** Initial set of Tools for CranioZ  
**Related documents:** Tool System Architectural Specification, Commands Specification, Scene Specification

---

## 1. Purpose and Conventions

This catalog defines the initial set of Tools to be registered in the CranioZ Tool Registry. It establishes stable identities, presentation regions, and contextual requirements. It does not define operational logic, which belongs to Commands and Application Services.

**Conventions & Policies:**
- **Identifier:** `<domain>.<operation>` (stable, independent of UI). Identifiers must always be in English to ensure stability across scripts, workflows, and MCP automations.
- **Type:** ActionTool (discrete) or InteractiveTool (continuous session).
- **Region:** Left (interaction/operation) or Right (control/visibility). This is a UI hint, not a structural property.
- **Localization:** The `label` and `description` fields in the tables below use Portuguese as a placeholder. The implementation must use translation keys (i18n) to support multiple languages without changing the Tool's `identifier`.
- **Multi-option Actions:** ActionTools that represent a choice (e.g., grid layout, view presets) must be implemented as a single Tool with a parameter specification (`ToolParameter`) or as a Tool Flyout of independent Tools. The choice should be driven by UX testing, but the underlying commands remain distinct.
- **Delegation:** Tools like Undo, Redo, and Cancel hold no operational logic. They strictly dispatch requests to the `ToolManager` (for active sessions) and the `CommandStack` (for history).

---

## 2. Global Core Tools (`core.*`)

These Tools are application-wide, available regardless of the active module or editor. They govern navigation, general object manipulation, and application-level state.

### 2.1 Selection and Transformation (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `core.select` | Selecionar | Seleciona um único objeto | InteractiveTool | Selection |
| `core.multi_select` | Seleção Múltipla | Seleciona múltiplos objetos | InteractiveTool | Selection |
| `core.clear_selection` | Limpar Seleção | Remove a seleção atual | ActionTool | Selection |
| `core.move` | Mover | Move o objeto selecionado | InteractiveTool | Modeling |
| `core.rotate` | Girar | Gira o objeto selecionado | InteractiveTool | Modeling |
| `core.scale` | Escalar | Escala o objeto selecionado | InteractiveTool | Modeling |
| `core.align` | Alinhar Objetos | Alinha objetos com base em eixos | InteractiveTool | Modeling |

### 2.2 Application and System (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `core.undo` | Desfazer | Reverte a última ação do histórico | ActionTool | Application |
| `core.redo` | Refazer | Reaplica a última ação desfeita | ActionTool | Application |
| `core.save` | Salvar Projeto | Salva o estado atual do projeto | ActionTool | Application |
| `core.cancel` | Cancelar Operação | Cancela a Tool ativa no momento | ActionTool | Application |

### 2.3 General Navigation and Visibility (Right Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `core.view_maximize` | Maximizar Vista | Expande o visor atual | ActionTool | Visualization |
| `core.view_grid` | Grade de Visores | Altera o layout da grade (ex: 4x4, 2x2) | ActionTool | Visualization |
| `core.view_bg_color` | Cor de Fundo | Altera a cor do fundo do visor | ActionTool | Visualization |
| `core.view_projection` | Projeção | Alterna entre ortogonal e perspectiva | ActionTool | Navigation |
| `core.view_presets` | Vistas Padrão | Altera para vistas pré-definidas (Frontal, etc.) | ActionTool | Navigation |
| `core.pan` | Panorâmica | Move a câmera pela cena | InteractiveTool | Navigation |
| `core.orbit` | Órbita | Rotaciona a câmera ao redor do centro | InteractiveTool | Navigation |
| `core.zoom` | Zoom | Aproxima ou afasta a câmera | InteractiveTool | Navigation |
| `core.lock_rotation_h` | Bloquear Giro H | Impede rotação horizontal | ActionTool | Navigation |
| `core.lock_rotation_v` | Bloquear Giro V | Impede rotação vertical | ActionTool | Navigation |
| `core.toggle_ruler` | Régua | Exibe ou oculta a régua de medição | ActionTool | Visualization |
| `core.toggle_visibility` | Mostrar/Ocultar | Alterna a visibilidade do objeto selecionado | ActionTool | Visualization |
| `core.set_opacity` | Opacidade | Ajusta a opacidade do objeto | ActionTool | Visualization |
| `core.set_representation` | Representação | Altera para Sólido, Wireframe ou Pontos | ActionTool | Visualization |
| `core.print_view` | Imprimir Visor | Exporta a imagem do visor atual | ActionTool | Documentation |

---

## 3. General Annotation and Measurement (`annotation.*`, `measurement.*`)

These Tools apply across multiple Editors. Module-specific versions exist only if their contextual constraints differ significantly.

### 3.1 Annotation (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `annotation.add_note` | Adicionar Anotação | Insere uma nota de texto na cena | InteractiveTool | Annotation |
| `annotation.add_landmark` | Adicionar Marco | Adiciona um ponto de referência genérico | InteractiveTool | Annotation |

### 3.2 Measurement (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `measurement.distance` | Medir Distância | Mede a distância entre dois pontos | InteractiveTool | Measurement |
| `measurement.angle` | Medir Ângulo | Mede o ângulo entre três pontos | InteractiveTool | Measurement |

---

## 4. Tomography Module (`tomography.*`)

### 4.1 Interaction Tools (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `tomography.brightness_contrast` | Brilho/Contraste | Ajusta o brilho e contraste da imagem | InteractiveTool | Visualization |
| `tomography.probe_hu` | Sonda de HU | Lê o valor Hounsfield em um ponto | InteractiveTool | Measurement |
| `tomography.transform_3d` | Translação/Rotação 3D | Transforma o volume em 3D | InteractiveTool | Modeling |
| `tomography.roi` | ROI | Define uma Região de Interesse | InteractiveTool | Measurement |
| `tomography.draw_nerve` | Desenhar Nervo | Traça o caminho de um nervo | InteractiveTool | Annotation |
| `tomography.remove_3d_part` | Remover Parte 3D | Remove uma seção do volume 3D | InteractiveTool | Modeling |
| `tomography.paint_3d` | Pintar Volume 3D | Pinta voxels diretamente no volume 3D | InteractiveTool | Segmentation |

### 4.2 Control Tools (Right Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `tomography.toggle_mpr` | MPR | Ativa o modo Multi-Planar Reconstruction | ActionTool | Visualization |
| `tomography.invert_slices` | Inverter Slides | Inverte lateralmente as fatias da TC | ActionTool | Visualization |
| `tomography.animate_slices` | Animar Slides | Reproduz os cortes em animação | ActionTool | Visualization |
| `tomography.color_lut` | Color LUT | Aplica tabelas de cores (LUTs) | ActionTool | Visualization |
| `tomography.invert_luts` | Inverter LUTs | Inverte a tabela de cores atual | ActionTool | Visualization |

*Nota: `tomography.paint_3d` e `segmentation.paint_masks` compartilham o mesmo comando subjacente, mas diferem no contexto: o primeiro atua diretamente no volume (voxels), enquanto o segundo atua sobre a máscara de segmentação.*

---

## 5. Segmentation Module (`segmentation.*`)

### 5.1 Interaction Tools (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `segmentation.paint_masks` | Pintar Máscaras | Pinta a máscara de segmentação | InteractiveTool | Segmentation |
| `segmentation.erase_masks` | Apagar Máscaras | Apaga partes da máscara | InteractiveTool | Segmentation |
| `segmentation.threshold` | Threshold | Segmenta baseado em limiar de densidade | InteractiveTool | Segmentation |
| `segmentation.region_growing` | Region Growing | Segmenta a partir de um ponto semente | InteractiveTool | Segmentation |
| `segmentation.select_models` | Selecionar Modelos | Seleciona o modelo segmentado | InteractiveTool | Selection |
| `segmentation.remove_parts` | Remover Partes | Remove partes da malha gerada | InteractiveTool | Modeling |
| `segmentation.fill_holes` | Fechar Buracos | Preenche buracos na malha | ActionTool | Modeling |
| `segmentation.remove_small` | Remover Pequenos | Remove componentes desconectados | ActionTool | Modeling |
| `segmentation.keep_largest` | Manter Maior | Isola o maior componente conectado | ActionTool | Modeling |
| `segmentation.smooth_mesh` | Suavizar Malha | Aplica suavização à malha | ActionTool | Modeling |
| `segmentation.decimate_mesh` | Decimar Malha | Reduz a contagem de polígonos | ActionTool | Modeling |
| `segmentation.generate_3d` | Gerar Modelo 3D | Converte a máscara em malha 3D | ActionTool | Modeling |
| `segmentation.ai` | Segmentação por IA | Executa segmentação automática (Requer confirmação) | ActionTool | Segmentation |

---

## 6. Registration Module (`registration.*`)

### 6.1 Interaction Tools (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `registration.point_to_point` | Registro Ponto-a-Ponto | Alinha usando pontos correspondentes | InteractiveTool | Planning |
| `registration.surface` | Registro por Superfície | Alinha usando correspondência de superfície | InteractiveTool | Planning |
| `registration.refine` | Refinar Registro | Refina o alinhamento existente | ActionTool | Planning |
| `registration.fuse_models` | Fusionar Modelos | Combina TC e STL (Requer registro existente) | ActionTool | Planning |

---

## 7. Cephalometry Module (`cephalometry.*`)

### 7.1 Interaction Tools (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `cephalometry.select_point` | Selecionar Ponto | Seleciona um ponto cefalométrico | InteractiveTool | Selection |
| `cephalometry.add_primary` | Adicionar Ponto Cefalométrico | Adiciona um ponto principal | InteractiveTool | Annotation |
| `cephalometry.add_secondary` | Adicionar Ponto Secundário | Adiciona um ponto secundário | InteractiveTool | Annotation |
| `cephalometry.convert_point` | Converter Ponto | Alterna entre primário e secundário | ActionTool | Annotation |
| `cephalometry.remove_point` | Remover Ponto | Remove o ponto selecionado | ActionTool | Annotation |
| `cephalometry.connect_points` | Conectar Pontos | Cria linhas/planos entre pontos | InteractiveTool | Annotation |
| `cephalometry.create_plane` | Criar Plano | Cria um plano a partir de pontos | InteractiveTool | Modeling |
| `cephalometry.create_region` | Criar Região | Define uma região anatômica | InteractiveTool | Modeling |
| `cephalometry.calculate_analysis` | Calcular Análise | Calcula Steiner, McNamara, Jarabak | ActionTool | Analysis |
| `cephalometry.define_reference` | Definir Planos de Ref. | Define Frankfurt, Sagital Mediano | InteractiveTool | Planning |
| `cephalometry.natural_head_pos` | Posição Natural da Cabeça | Define a orientação natural da cabeça | InteractiveTool | Planning |

### 7.2 Control Tools (Right Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `cephalometry.set_primary_size` | Tamanho Ponto Cefalométrico | Ajusta o diâmetro do ponto na tela | ActionTool | Visualization |
| `cephalometry.set_secondary_size` | Tamanho Ponto Secundário | Ajusta o diâmetro do ponto na tela | ActionTool | Visualization |

---

## 8. Osteotomy Module (`osteotomy.*`)

### 8.1 Interaction Tools (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `osteotomy.select` | Selecionar Objetos | Seleciona segmentos ou objetos | InteractiveTool | Selection |
| `osteotomy.move` | Mover Objetos | Move objetos selecionados | InteractiveTool | Modeling |
| `osteotomy.rotate` | Girar Objetos | Gira objetos selecionados | InteractiveTool | Modeling |
| `osteotomy.align_midline` | Alinhar Linha Média | Alinha o segmento à linha média | InteractiveTool | Planning |
| `osteotomy.complex_manipulation` | Manipular Complexo | Manipula o complexo maxilomandibular | InteractiveTool | Planning |
| `osteotomy.define_plane` | Definir Plano de Corte | Define um plano de osteotomia | InteractiveTool | Planning |
| `osteotomy.define_curve` | Definir Curva de Corte | Define uma curva de osteotomia | InteractiveTool | Planning |
| `osteotomy.create_lefort_i` | Criar Le Fort I | Cria a osteotomia Le Fort I | InteractiveTool | Planning |
| `osteotomy.create_bsso` | Criar BSSO | Cria a osteotomia BSSO | InteractiveTool | Planning |
| `osteotomy.create_genioplasty` | Criar Genioplastia | Cria a osteotomia de genioplastia | InteractiveTool | Planning |
| `osteotomy.separate_segments` | Separar Segmentos | Separa os segmentos ósseos (Requer confirmação) | ActionTool | Planning |
| `osteotomy.numeric_movement` | Mov. Numérica | Move o segmento via coordenadas (mm/graus) | ActionTool | Planning |
| `osteotomy.reset_position` | Resetar Posição | Retorna o segmento à posição original | ActionTool | Planning |
| `osteotomy.set_pivot` | Definir Pivô | Define o centro de rotação | InteractiveTool | Planning |
| `osteotomy.set_ref_system` | Definir Referência | Define eixos Global, Local ou Anatômico | ActionTool | Planning |

### 8.2 Control Tools (Right Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `osteotomy.view_single` | Vista: Um Modelo | Exibe apenas um modelo | ActionTool | Navigation |
| `osteotomy.view_front_right` | Vista: Frontal/Direita | Exibe vista frontal e direita | ActionTool | Navigation |
| `osteotomy.view_front_left` | Vista: Frontal/Esquerda | Exibe vista frontal e esquerda | ActionTool | Navigation |
| `osteotomy.toggle_ruler` | Régua Interativa | Permite medir puxando uma linha | InteractiveTool | Measurement |
| `osteotomy.toggle_collision` | Colisão | Permite ou proíbe colisão óssea | ActionTool | Application |
| `osteotomy.thickness_map` | Mapa de Espessura | Exibe mapa de cores por espessura | ActionTool | Visualization |
| `osteotomy.toggle_pre_post` | Pre-op / Pós-op | Alterna entre posição inicial e simulada | ActionTool | Visualization |
| `osteotomy.place_splint` | Posicionar Splint | Posiciona o wafer cirúrgico | InteractiveTool | Planning |

---

## 9. Osteosynthesis Module (`osteosynthesis.*`)

### 9.1 Interaction Tools (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `osteosynthesis.select` | Selecionar | Seleciona objetos | InteractiveTool | Selection |
| `osteosynthesis.move` | Mover | Move objetos | InteractiveTool | Modeling |
| `osteosynthesis.rotate` | Girar | Gira objetos | InteractiveTool | Modeling |
| `osteosynthesis.create_plate` | Criar Placa | Cria uma nova placa de fixação | InteractiveTool | Planning |
| `osteosynthesis.add_hole` | Adicionar Furo | Cria um segmento de furo na placa | InteractiveTool | Planning |
| `osteosynthesis.remove_hole` | Remover Furo | Remove um segmento de furo | ActionTool | Planning |
| `osteosynthesis.convert_hole` | Converter Furo | Converte furo em segmento sem furos | ActionTool | Planning |
| `osteosynthesis.create_mesh` | Criar Malha | Gera a malha da placa | ActionTool | Modeling |

---

## 10. Dental Implants Module (`implant.*`)

### 10.1 Interaction Tools (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `implant.select` | Selecionar | Seleciona objetos | InteractiveTool | Selection |
| `implant.move` | Mover | Move objetos | InteractiveTool | Modeling |
| `implant.rotate` | Girar | Gira objetos | InteractiveTool | Modeling |
| `implant.load_tooth` | Carregar Dente | Adiciona um dente da biblioteca | ActionTool | Planning |
| `implant.load_prosthetic` | Carregar Protético | Adiciona componente protético | ActionTool | Planning |
| `implant.load_implant` | Carregar Implante | Adiciona implante dentário | ActionTool | Planning |
| `implant.load_pin` | Carregar Pin | Adiciona um pino | ActionTool | Planning |
| `implant.create_mandibular_nerve` | Criar Nervo Mandibular | Representa o nervo a partir da TC | ActionTool | Modeling |
| `implant.clinical_validation` | Validação Clínica | Análise de segurança anatômica | ActionTool | Analysis |
| `implant.design_surgical_guide` | Desenhar Guia | Cria a guia cirúrgica (Requer confirmação) | ActionTool | Planning |
| `implant.print_guide_text` | Imprimir Texto | Adiciona texto na guia | ActionTool | Documentation |

---

## 11. Occlusion Module (`occlusion.*`)

### 11.1 Interaction Tools (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `occlusion.check_collision` | Verificar Colisão | Analisa contatos oclusais | ActionTool | Analysis |
| `occlusion.show_contacts` | Exibir Contatos | Destaca os pontos de contato | ActionTool | Visualization |
| `occlusion.adjust_occlusion` | Ajustar Oclusão | Move dentes para ajustar contato | InteractiveTool | Planning |

---

## 12. Analysis Module (`analysis.*`)

### 12.1 Interaction Tools (Left Toolbar)
| Identifier | Label (PT) | Description | Type | Category |
|---|---|---|---|---|
| `analysis.fea_setup` | Configurar FEA | Define malha e propriedades para FEA | InteractiveTool | Analysis |
| `analysis.fea_run` | Executar FEA | Roda a simulação de elementos finitos | ActionTool | Analysis |
| `analysis.fea_view_results` | Ver Resultados FEA | Exibe tensões e deformações | ActionTool | Analysis |
| `analysis.grid_setup` | Configurar Grid | Define parâmetros de grade de análise | InteractiveTool | Analysis |

---

## 13. Deferred Tools (Out of MVP Scope)

The following Tools are formally deferred from the initial implementation (MVP) to future phases:
- `osteotomy.history_playback` (History Playback is deferred per the Temporal and Animation System scope note).
- `osteotomy.timeline_animations` (Dependent on Animation Editor).
- Animation and Simulation Tools.

---

## 14. Catalog Invariants

1. Tools are registered uniquely by their `identifier`.
2. A Tool's `identifier` must not change if its label, icon, or region changes.
3. Tools sharing similar identity across modules (e.g., `select`, `move`, `rotate`) should reuse the same core Tool implementation when context permits.
4. Tools that alter the clinical state irreversibly (e.g., `segmentation.ai`, `implant.design_surgical_guide`, `osteotomy.separate_segments`) must declare `requires_confirmation = True` in their contract.
5. Contextual requirements must be evaluated via `is_available` and `is_enabled` using the `ToolContext`.
6. Global Core Tools must be available across Editors unless explicitly hidden by UI configuration.
7. The `Tool` contract must include a `requires_confirmation: bool` field to allow the UI to prompt the user before dispatching the underlying Command.