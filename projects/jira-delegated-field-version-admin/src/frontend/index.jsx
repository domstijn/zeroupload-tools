import React, { useEffect, useState } from 'react';
import ForgeReconciler, {
  Button,
  Heading,
  Label,
  Lozenge,
  SectionMessage,
  Stack,
  Tab,
  TabList,
  TabPanel,
  Tabs,
  Text,
  TextArea,
  Textfield,
} from '@forge/react';
import { invoke } from '@forge/bridge';

function App() {
  const [status, setStatus] = useState(null);
  const [fieldId, setFieldId] = useState('customfield_10100');
  const [contextId, setContextId] = useState('10100');
  const [csvText, setCsvText] = useState('parent_value,value,disabled\n,Europe,false\n');
  const [previewResult, setPreviewResult] = useState(null);
  const [applyStatus, setApplyStatus] = useState('');

  const [syncKind, setSyncKind] = useState('version');
  const [sourceName, setSourceName] = useState('v2027.1');
  const [targetProjectKeys, setTargetProjectKeys] = useState('CORE,WEB,MOBILE');
  const [syncResult, setSyncResult] = useState(null);

  const [policyId, setPolicyId] = useState('pol-release-1');
  const [policyGrantee, setPolicyGrantee] = useState('');
  const [auditEntries, setAuditEntries] = useState([]);
  const [rollbackPreview, setRollbackPreview] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    invoke('evaluateStatus', {})
      .then((res) => {
        if (res?.ok === false) {
          setErrorMsg(`${res.error}: ${res.reason || 'Status check failed'}`);
        } else {
          setStatus(res);
        }
      })
      .catch((err) => setErrorMsg(String(err?.message || err)));
  }, []);

  const handlePreviewDiff = async () => {
    setErrorMsg('');
    setApplyStatus('');
    try {
      const res = await invoke('previewOptionDiff', { fieldId, contextId, csvText });
      if (!res?.ok) {
        setErrorMsg(`${res?.error || 'ERROR'}: ${res?.reason || 'Preview blocked'}`);
        return;
      }
      setPreviewResult(res.diff);
    } catch (err) {
      setErrorMsg(String(err?.message || err));
    }
  };

  const handleApplyDiff = async () => {
    setErrorMsg('');
    setApplyStatus('');
    try {
      const res = await invoke('applyOptionDiff', { fieldId, contextId, csvText, allowDelete: false });
      if (!res?.ok) {
        setErrorMsg(`${res?.error || 'ERROR'}: ${res?.reason || 'Apply blocked'}`);
        return;
      }
      setApplyStatus(`Committed operation ${res.audit.opId}`);
    } catch (err) {
      setErrorMsg(String(err?.message || err));
    }
  };

  const handlePlanSync = async (execute = false) => {
    setErrorMsg('');
    try {
      const targetProjects = targetProjectKeys
        .split(',')
        .map((k) => k.trim())
        .filter(Boolean)
        .map((key) => ({ id: key, key }));
      const payload = syncKind === 'component'
        ? { kind: 'component', sourceComponent: { name: sourceName, assigneeType: 'PROJECT_DEFAULT' }, targetProjects }
        : { kind: 'version', sourceVersion: { name: sourceName }, targetProjects };
      const res = await invoke(execute ? 'executeSync' : 'planSync', payload);
      if (!res?.ok) {
        setErrorMsg(`${res?.error || 'ERROR'}: ${res?.reason || 'Sync failed'}`);
        return;
      }
      setSyncResult(res.plan);
    } catch (err) {
      setErrorMsg(String(err?.message || err));
    }
  };

  const handleSavePolicy = async () => {
    setErrorMsg('');
    try {
      const res = await invoke('savePolicy', {
        policy: {
          id: policyId,
          enabled: true,
          targetType: 'field_options',
          fieldId,
          contextId,
          granteeAccountIds: policyGrantee ? [policyGrantee] : [],
          allowedActions: ['option_read', 'option_create', 'option_update'],
          allowDelete: false,
        },
      });
      if (!res?.ok) {
        setErrorMsg(`${res?.error || 'ERROR'}: ${res?.reason || 'Policy save failed'}`);
      }
    } catch (err) {
      setErrorMsg(String(err?.message || err));
    }
  };

  const handleLoadAuditAndRollback = async (opId) => {
    setErrorMsg('');
    try {
      if (!opId) {
        const res = await invoke('listAuditEntries', {});
        if (!res?.ok) {
          setErrorMsg(`${res?.error || 'ERROR'}: ${res?.reason || 'Failed loading audit entries'}`);
          return;
        }
        setAuditEntries(res.entries || []);
        return;
      }
      const rb = await invoke('planRollback', { opId });
      if (!rb?.ok) {
        setErrorMsg(`${rb?.error || 'ERROR'}: ${rb?.reason || 'Rollback plan failed'}`);
        return;
      }
      setRollbackPreview(rb.rollback);
    } catch (err) {
      setErrorMsg(String(err?.message || err));
    }
  };

  return (
    <Stack space="space.200">
      <Heading as="h2">DelegateOps — Scoped Field Options & Release Sync</Heading>
      {status?.license && !status.license.allowed && (
        <SectionMessage appearance="warning" title="Read-Only Mode (License Inactive)">
          <Text>{status.license.reason}</Text>
        </SectionMessage>
      )}
      {errorMsg && (
        <SectionMessage appearance="error" title="Action Blocked">
          <Text>{errorMsg}</Text>
        </SectionMessage>
      )}
      <Lozenge appearance="success">Runs on Atlassian · Zero External Egress</Lozenge>
      <Tabs id="delegateops-tabs">
        <TabList>
          <Tab>Custom Field Options & CSV</Tab>
          <Tab>Versions & Components</Tab>
          <Tab>Delegation Policies & Rollback</Tab>
        </TabList>
        <TabPanel>
          <Stack space="space.150">
            <Label labelFor="delegateops-field-id">Custom Field ID</Label>
            <Textfield id="delegateops-field-id" name="fieldId" value={fieldId} onChange={(e) => setFieldId(e.target.value)} />
            <Label labelFor="delegateops-context-id">Context ID</Label>
            <Textfield id="delegateops-context-id" name="contextId" value={contextId} onChange={(e) => setContextId(e.target.value)} />
            <Label labelFor="delegateops-csv-text">Desired Options CSV</Label>
            <TextArea id="delegateops-csv-text" name="csvText" value={csvText} onChange={(e) => setCsvText(e.target.value)} />
            <Button appearance="primary" onClick={handlePreviewDiff}>Preview Diff (Dry-Run)</Button>
            <Button appearance="default" onClick={handleApplyDiff}>Apply Option Changes (Safe Soft-Disable)</Button>
            {previewResult && (
              <SectionMessage appearance="information" title="Pre-Flight Diff Ready">
                <Text>
                  Creates: {previewResult.summary.creates} | Updates: {previewResult.summary.updates} | Soft-Disables: {previewResult.summary.disables}
                </Text>
              </SectionMessage>
            )}
            {applyStatus && <Text>{applyStatus}</Text>}
          </Stack>
        </TabPanel>
        <TabPanel>
          <Stack space="space.150">
            <Label labelFor="delegateops-sync-kind">Entity Kind (version | component)</Label>
            <Textfield id="delegateops-sync-kind" name="syncKind" value={syncKind} onChange={(e) => setSyncKind(e.target.value)} />
            <Label labelFor="delegateops-source-name">Source Version or Component Name</Label>
            <Textfield id="delegateops-source-name" name="sourceName" value={sourceName} onChange={(e) => setSourceName(e.target.value)} />
            <Label labelFor="delegateops-target-projects">Target Project Keys (comma-separated)</Label>
            <Textfield id="delegateops-target-projects" name="targetProjectKeys" value={targetProjectKeys} onChange={(e) => setTargetProjectKeys(e.target.value)} />
            <Button appearance="primary" onClick={() => handlePlanSync(false)}>Preview Sync Delta</Button>
            <Button appearance="default" onClick={() => handlePlanSync(true)}>Execute Sync Across Projects</Button>
            {syncResult && (
              <Text>
                Creates: {syncResult.summary.creates} | Updates: {syncResult.summary.updates} | Skips: {syncResult.summary.skips}
              </Text>
            )}
          </Stack>
        </TabPanel>
        <TabPanel>
          <Stack space="space.150">
            <Label labelFor="delegateops-policy-id">Policy ID</Label>
            <Textfield id="delegateops-policy-id" name="policyId" value={policyId} onChange={(e) => setPolicyId(e.target.value)} />
            <Label labelFor="delegateops-policy-grantee">Grantee Account ID</Label>
            <Textfield id="delegateops-policy-grantee" name="policyGrantee" value={policyGrantee} onChange={(e) => setPolicyGrantee(e.target.value)} />
            <Button appearance="primary" onClick={handleSavePolicy}>Save Scoped Policy</Button>
            <Button appearance="default" onClick={() => handleLoadAuditAndRollback('')}>Load Audit History</Button>
            {auditEntries.map((entry) => (
              <Button key={entry.opId} onClick={() => handleLoadAuditAndRollback(entry.opId)}>
                Plan Rollback: {entry.opId}
              </Button>
            ))}
            {rollbackPreview && (
              <Text>
                Rollback {rollbackPreview.opId} — Conflicts: {rollbackPreview.conflicts.length}
              </Text>
            )}
          </Stack>
        </TabPanel>
      </Tabs>
    </Stack>
  );
}

ForgeReconciler.render(<App />);
