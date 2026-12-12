"""Generate the editable Power BI semantic model source (TMDL + M + DAX)."""
import json
from pathlib import Path
from simulate import FIELDS
ROOT=Path(__file__).parent
MONEY='$#,0.00;($#,0.00);$0.00'
INTEGER='#,0'
PERCENT='0.0%;(0.0%);0.0%'
STRINGS={"EntryChannel","ServiceName","MonthName","PeriodGroup","HandlingChannel","StageName"}
MEASURES={}
def measure(name,expr,fmt=MONEY,folder="01 — Cost and activity"):
    MEASURES[name]=(expr,fmt,folder)
measure('Journeys','COUNTROWS(Journey)',INTEGER)
measure('Touches','COUNTROWS(Touch)',INTEGER)
measure('Labor cost','DIVIDE(SUM(Journey[CostCents]), 100)')
measure('Cost per journey','DIVIDE([Labor cost], [Journeys])')
measure('Repeat journeys','SUM(Journey[Repeat7Day])',INTEGER,'02 — Repeat contact')
measure('7-day repeat rate','DIVIDE([Repeat journeys], [Journeys])',PERCENT,'02 — Repeat contact')
measure('Repeat labor cost','DIVIDE(SUM(Journey[RepeatCostCents]), 100)',MONEY,'02 — Repeat contact')
measure('Repeat share of cost','DIVIDE([Repeat labor cost], [Labor cost])',PERCENT,'02 — Repeat contact')
measure('Labor from activity','DIVIDE(SUM(Touch[LaborCents]), 100)',MONEY,'04 — Audit')
measure('Cost tie-out','[Labor cost] - [Labor from activity]',MONEY,'04 — Audit')
for h in ('H1','H2'):
    for label in ('Labor cost','Journeys'):
        measure(f'{h} {label.lower()}', f'CALCULATE([{label}], REMOVEFILTERS(\'Month\'), \'Month\'[PeriodGroup] = "{h}")',INTEGER if label=='Journeys' else MONEY,'03 — Fixed-half bridge')
BRIDGE={
'Cost change':'[H2 labor cost] - [H1 labor cost]',
'Volume effect':'IF([H1 journeys] > 0, ([H2 journeys] - [H1 journeys]) * DIVIDE([H1 labor cost], [H1 journeys]))',
'H2 cost at H1 rates':"""VAR HasBaseline = [H1 journeys] > 0
RETURN IF(HasBaseline,
    SUMX(
        CROSSJOIN(VALUES(Origin[OriginID]), VALUES(Service[ServiceID])),
        VAR N1 = CALCULATE([H1 journeys])
        VAR N2 = CALCULATE([H2 journeys])
        VAR P1 = DIVIDE(CALCULATE([H1 labor cost]), N1)
        VAR P2 = DIVIDE(CALCULATE([H2 labor cost]), N2)
        RETURN N2 * COALESCE(P1, P2)
    )
)""",
'Mix effect':'IF([H1 journeys] > 0, [H2 cost at H1 rates] - [H1 labor cost] - [Volume effect])',
'Unit cost effect':'IF([H1 journeys] > 0, [H2 labor cost] - [H2 cost at H1 rates])',
'Bridge tie-out':'IF([H1 journeys] > 0, [Cost change] - [Volume effect] - [Mix effect] - [Unit cost effect])'
}
for name,ex in BRIDGE.items(): measure(name,ex,MONEY,'03 — Fixed-half bridge')
measure('Bridge step', 'SWITCH(SELECTEDVALUE(BridgeStage[StageID]), 1, [Volume effect], 2, [Mix effect], 3, [Unit cost effect])',MONEY,'03 — Fixed-half bridge')

def put(path,contents):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(contents,encoding='utf-8',newline='\n')
def js(path,schema,**obj):
    put(path,json.dumps({"$schema":"https://developer.microsoft.com/json-schemas/fabric/"+schema+"/schema.json",**obj},indent=2)+'\n')

def m_partition(name, columns):
    types=", ".join('{'+json.dumps(c)+', '+('type text' if c in STRINGS else 'Int64.Type')+'}' for c in columns)
    return ('\tpartition '+name+' = m\n\t\tmode: import\n\t\tsource =\n'
            '\t\t\t\tlet\n'
            f'\t\t\t\t    Rows = Csv.Document(File.Contents(DataRoot & "/" & "{name}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n'
            '\t\t\t\t    Headers = Table.PromoteHeaders(Rows, [PromoteAllScalars=true]),\n'
            f'\t\t\t\t    Typed = Table.TransformColumnTypes(Headers, {{{types}}}, "en-US")\n'
            '\t\t\t\tin\n\t\t\t\t    Typed\n')
def objstr(s): return "'"+s.replace("'","''")+"'"
def build_model(root):
    md=root/'ServiceCost.SemanticModel'
    definition=md/'definition'
    js(md/'definition.pbism','item/semanticModel/definitionProperties/1.0.0',version='4.2',settings={'qnaEnabled':False})
    put(definition/'database.tmdl','database\n\tcompatibilityLevel: 1601\n')
    put(definition/'model.tmdl','model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n'+'\n'.join('ref table '+n for n in FIELDS)+'\n\nref expression DataRoot\n')
    root_path='C:/ServiceCost/data'
    put(definition/'expressions.tmdl','expression DataRoot = "'+root_path+'" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n')
    relationships=[]
    for f in ('Journey','Touch'):
        for d in ('Origin','Service','Month'):
            relationships.append(f'relationship {f}{d}\n\tfromColumn: {f}.{d}ID\n\ttoColumn: {d}.{d}ID\n')
    put(definition/'relationships.tmdl','\n'.join(relationships))
    for t,cols in FIELDS.items():
        out='table '+t+'\n'
        if t=='Journey':
            for name,(expr,fmt,folder) in MEASURES.items():
                expr='\n'+'\n'.join('\t\t\t'+l for l in expr.splitlines()) if '\n' in expr else ' '+expr
                out+=f'\n\tmeasure {objstr(name)} ={expr}\n\t\tformatString: {fmt}\n\t\tdisplayFolder: {folder}\n'
        for c in cols:
            out+=f'\n\tcolumn {c}\n\t\tdataType: {"string" if c in STRINGS else "int64"}\n\t\tsummarizeBy: none\n\t\tsourceColumn: {c}\n'
            if c.endswith('ID'):out+='\t\tisHidden\n'
            if c=='StageName':out+='\t\tsortByColumn: StageID\n'
        put(definition/'tables'/f'{t}.tmdl',out+'\n'+m_partition(t,cols))
    return md
