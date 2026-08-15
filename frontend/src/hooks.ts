export function useAuth() {
  const role = localStorage.getItem("role") || "";
  const email = localStorage.getItem("email") || "";
  const fullName = localStorage.getItem("fullName") || email.split("@")[0];
  const agencyName = localStorage.getItem("agencyName") || "AgencyDesk";
  const isClient = role === "client_user";
  const isAgency = role === "agency_admin" || role === "agency_member";
  const isAdmin = role === "agency_admin";
  return { role, email, fullName, agencyName, isClient, isAgency, isAdmin };
}
