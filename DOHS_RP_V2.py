import streamlit as st
import pandas as pd
from datetime import datetime

st.set_page_config(page_title='DOHS-RP 2.0', page_icon='🦷', layout='wide')
st.markdown('''<style>.stApp {background:#f4f8fc;color:#173451} [data-testid="stHeader"] {background:#f4f8fc} h1,h2,h3,p,label,[data-testid="stMetricValue"],[data-testid="stMetricLabel"] {color:#173451 !important} [data-testid="stMetric"] {background:white;border:1px solid #cbddeb;border-radius:12px;padding:16px} </style>''',unsafe_allow_html=True)
st.title('Digital Oral Health Screening and Referral Pathway')
st.caption('DOHS-RP 2.0 | Cape Breton University | Healthcare Technology & Innovation')
st.warning('Academic prototype only. Fictional patients only. Not a validated diagnostic or triage tool.')
items=['Lips','Tongue','Gums and oral tissues','Saliva','Natural teeth','Dentures','Oral cleanliness','Dental pain']
choices=['Not assessed','0 — Healthy','1 — Changes','2 — Unhealthy','Not applicable']
decisions=['Pending clinical review','Not indicated','Referral indicated — routine','Referral indicated — urgent']
statuses=['Not initiated','Initiated','Completed']
if 'records' not in st.session_state: st.session_state.records=[]
if 'eligible' not in st.session_state: st.session_state.eligible=0

def make_record(pid,age,sex,unit,reason,conditions,answers,minutes,decision,status):
    scores=[int(v[0]) for v in answers.values() if v[0] in '012']
    complete=all(v!='Not assessed' for v in answers.values())
    return {'Patient ID':pid,'Age':age,'Sex':sex,'Unit':unit,'Admission reason':reason,'Clinical characteristics':conditions,'Timestamp':datetime.now().isoformat(timespec='seconds'),**answers,'Assessment complete':complete,'Observed score':sum(scores),'Maximum assessed score':2*len(scores),'Screening outcome':int(sum(scores)>0) if complete else None,'Duration (min)':minutes,'Referral decision':decision,'Referral status':status}

def demo():
    specs=[(45,'Female',[1,1,1,1,1,4,1,1],3,1,0),(72,'Male',[2,2,3,2,3,4,3,2],5,2,1),(58,'Female',[1,1,2,1,2,4,1,0],2,0,0),(67,'Male',[1,1,2,2,1,4,2,1],4,2,2),(51,'Female',[1,1,1,1,1,4,1,1],3,1,0)]
    return [make_record(f'DEMO-{i+1:03}',a,s,'Adult medical inpatient unit','Simulated medical admission','Not specified',dict(zip(items,[choices[j] for j in v])),m,decisions[d],statuses[t]) for i,(a,s,v,m,d,t) in enumerate(specs)]

with st.sidebar:
    st.header('Demonstration controls')
    st.caption('Loading the sample replaces current session records.')
    if st.button('Load demonstration data'):
        st.session_state.records=demo(); st.session_state.eligible=6
    if st.button('Clear session data'):
        st.session_state.records=[]; st.session_state.eligible=0
    st.caption('Session-only storage. Export before closing. No EMR connection.')
assessment,referrals,dashboard,research=st.tabs(['Oral Health Assessment','Referral Management','Evaluation Dashboard','DAD Research Analytics'])
with assessment:
    with st.form('assessment',clear_on_submit=True):
        st.subheader('Patient information')
        a,b,c=st.columns(3)
        pid=a.text_input('Fictional patient ID',placeholder='DEMO-006')
        age=b.number_input('Age',18,120,65)
        sex=c.selectbox('Recorded sex',['Not specified','Female','Male','Other'])
        unit=st.selectbox('Hospital unit',['Adult medical inpatient unit','Other (demo)'])
        reason=st.text_input('Fictional reason for admission')
        conditions=st.multiselect('Clinical characteristics',['Diabetes','Cardiovascular condition','Respiratory condition','Other','Not specified'])
        st.subheader('OHAT-inspired assessment')
        answers={item:st.radio(item,choices if item in ['Natural teeth','Dentures'] else choices[:-1],horizontal=True) for item in items}
        minutes=st.number_input('Screening duration (minutes)',0.1,120.0,5.0,0.5)
        decision=st.selectbox('Clinician referral decision',decisions)
        st.caption('Referral decisions require clinical review, independent of score. Urgent concerns require immediate local clinical escalation.')
        save=st.form_submit_button('Save fictional assessment',type='primary')
    if save:
        if not pid.strip() or any(r['Patient ID']==pid.strip() for r in st.session_state.records): st.error('Enter a unique fictional patient ID.')
        else:
            r=make_record(pid.strip(),age,sex,unit,reason,', '.join(conditions),answers,minutes,decision,statuses[0]); st.session_state.records.append(r)
            st.success('Assessment saved. Outcome: '+('Incomplete' if not r['Assessment complete'] else 'Positive' if r['Screening outcome'] else 'Negative'))
            st.write(f"Observed score: {r['Observed score']}/{r['Maximum assessed score']}")
with referrals:
    st.subheader('Referral tracking')
    candidates=[r for r in st.session_state.records if r['Referral decision'].startswith('Referral indicated')]
    if not candidates: st.info('No indicated referrals in this session.')
    else:
        st.dataframe(pd.DataFrame(candidates)[['Patient ID','Referral decision','Referral status']],hide_index=True)
        selected=st.selectbox('Select fictional patient',[r['Patient ID'] for r in candidates])
        r=next(r for r in candidates if r['Patient ID']==selected)
        status=st.selectbox('Update referral status',statuses,index=statuses.index(r['Referral status']),key='status_'+selected)
        if st.button('Save referral update'): r['Referral status']=status; st.rerun()
with dashboard:
    st.subheader('Pilot evaluation — fictional data only')
    eligible=st.number_input('Total eligible patients in simulated cohort (0 = unknown)',min_value=0,step=1,key='eligible')
    if not st.session_state.records: st.info('Enter assessments or load demonstration data.')
    else:
        df=pd.DataFrame(st.session_state.records); n=len(df); complete=df[df['Assessment complete']]; c=len(complete); p=int((complete['Screening outcome']==1).sum())
        indicated=df[df['Referral decision'].str.startswith('Referral indicated')]; initiated=indicated[indicated['Referral status'].isin(statuses[1:])]; finished=int((initiated['Referral status']=='Completed').sum())
        def pct(a,b): return f'{100*a/b:.1f}% ({a}/{b})' if b else 'N/A'
        coverage=eligible>=n and eligible>0
        if eligible and not coverage: st.error('Eligible cohort cannot be smaller than entered unique patients.')
        med=complete['Duration (min)'].median() if c else None
        a,b,d=st.columns(3); a.metric('Assessments entered',n); b.metric('Complete among entered',pct(c,n)); d.metric('Positive among complete',pct(p,c))
        a,b,d=st.columns(3); a.metric('Eligible-patient completion',pct(c,eligible) if coverage else 'N/A'); b.metric('Median completed screening time',f'{med:.1f} min' if c else 'N/A'); d.metric('Referral completion',pct(finished,len(initiated)))
        st.write('Referrals initiated among indicated: '+pct(len(initiated),len(indicated)))
        st.subheader('Proposed performance targets')
        st.table(pd.DataFrame([['Eligible-patient completion','≥80%', 'Met' if c/eligible>=.8 else 'Below target'] if coverage else ['Eligible-patient completion','≥80%','Not assessable'],['Median screening time','≤5 min','Met' if med<=5 else 'Below target'] if c else ['Median screening time','≤5 min','Not assessable'],['Referral completion','≥80% within agreed timeframe','Timing not measured'],['Referral documentation','≥90%','Not independently measured'],['Staff acceptability','≥80%','Not measured']],columns=['Indicator','Proposed target','Simulated status']))
        st.bar_chart(pd.DataFrame({'Assessments':[c-p,p,n-c]},index=['Negative','Positive','Incomplete']))
        st.subheader('Observed oral findings by category')
        findings=pd.DataFrame({'Findings':[int(df[x].isin(choices[2:4]).sum()) for x in items],'Assessed':[int(df[x].isin(choices[1:4]).sum()) for x in items]},index=items)
        st.bar_chart(findings['Findings']); st.dataframe(findings); st.caption('Includes observed findings in incomplete assessments; counts are not disease prevalence.')
        st.dataframe(df,hide_index=True); st.download_button('Export fictional CSV',df.to_csv(index=False),'DOHS_RP_V2_demo.csv','text/csv')
with research:
    st.subheader('DAD retrospective exploratory analysis')
    st.caption('Fixed aggregate results from the prior analysis; not connected to simulated patient records.')
    a,b,c=st.columns(3); a.metric('Hospital records','5,441'); b.metric('Records with K00–K14','33'); c.metric('Recorded proportion','0.61%')
    st.subheader('Oral diagnostic code occurrences'); st.bar_chart(pd.Series({'K07':16,'K12':11,'K08':4,'K11':4,'K02':3,'K04':2,'K09':1,'K01':1},name='Occurrences')); st.caption('42 occurrences across 33 records.')
    st.subheader('Recorded oral diagnosis by sex'); st.bar_chart(pd.Series({'Male':100*19/2146,'Female':100*14/3295},name='Percent')); st.caption('OR 2.09; p=0.0476; exploratory, multiple comparisons.')
    st.table(pd.DataFrame([['Oral code in first field','18/33 (54.55%)'],['Oral code only in later fields','15/33 (45.45%)'],['Comorbidity codes 3–4','5/255 (1.96%)'],['Any procedure recorded','25/33 vs 3252/5408'],['Procedure association','OR 2.072; p=0.0752']],columns=['Indicator','Finding']))
    st.info('Administrative coding frequency is not clinical disease prevalence. Comorbidity definitions and first-listed diagnosis role require verification. No causal conclusions.')
st.caption('Academic demonstration. No real patient information. Clinical scoring, referral rules and institutional integration require validation.')
