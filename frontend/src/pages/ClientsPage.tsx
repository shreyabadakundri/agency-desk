import { useEffect, useState } from "react";
import { api, Client } from "../api";
import { useToast } from "../Toast";
import { useAuth } from "../hooks";

export function ClientsPage() {
  const { isAdmin } = useAuth();
  const { toast } = useToast();
  const [clients, setClients] = useState<Client[]>([]);
  const [emails, setEmails] = useState<Record<string, string>>({});
  const [inviteLinks, setInviteLinks] = useState<Record<string, string>>({});
  const [error, setError] = useState("");

  useEffect(() => {
    api.clients().then(setClients).catch((e) => setError(e.message));
  }, []);

  async function sendInvite(clientId: string) {
    const email = emails[clientId]?.trim();
    if (!email) return;
    try {
      const invite = await api.inviteClient(clientId, email);
      const link = `${window.location.origin}/accept-invite?token=${invite.token}`;
      setInviteLinks((prev) => ({ ...prev, [clientId]: link }));
      toast(`Invite sent to ${email}`);
    } catch (e) {
      toast(e instanceof Error ? e.message : "Invite failed", "error");
    }
  }

  if (!isAdmin) {
    return (
      <div className="card empty-state">
        <p>Client management is available to agency admins only.</p>
      </div>
    );
  }

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Clients</h1>
          <p>Manage client accounts and send portal invitations.</p>
        </div>
      </div>
      {error && <p className="error">{error}</p>}
      <div className="client-list">
        {clients.map((c) => (
          <div key={c.id} className="card client-card">
            <div className="client-card-head">
              <div className="client-avatar">{c.name.charAt(0)}</div>
              <div>
                <h3>{c.name}</h3>
                <p className="muted">Client organization</p>
              </div>
            </div>
            <div className="invite-form">
              <label>Invite to client portal</label>
              <div className="invite-row">
                <input
                  type="email"
                  placeholder="client@company.com"
                  value={emails[c.id] || ""}
                  onChange={(e) => setEmails((prev) => ({ ...prev, [c.id]: e.target.value }))}
                />
                <button className="btn btn-primary" onClick={() => sendInvite(c.id)}>
                  Send invite
                </button>
              </div>
              {inviteLinks[c.id] && (
                <div className="invite-link-box">
                  <span className="muted">Share this link:</span>
                  <code>{inviteLinks[c.id]}</code>
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => {
                      navigator.clipboard.writeText(inviteLinks[c.id]);
                      toast("Link copied to clipboard");
                    }}
                  >
                    Copy
                  </button>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </>
  );
}
