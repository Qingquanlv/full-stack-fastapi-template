import { useQuery } from "@tanstack/react-query"
import { z } from "zod"

import { type Role, UsersService } from "@/client"
import { Checkbox } from "@/components/ui/checkbox"

export const roleSelection = z
  .array(z.custom<Role>((code) => typeof code === "string" && code.length > 0))
  .min(1, "Select at least one role")

export function roleLabel(code: Role) {
  return code.charAt(0).toUpperCase() + code.slice(1).replace(/_/g, " ")
}

export function RoleChoices({
  value,
  onChange,
}: {
  value: Role[]
  onChange: (roles: Role[]) => void
}) {
  const roles = useQuery({
    queryKey: ["assignableRoles"],
    queryFn: async () => (await UsersService.listRoles()).data,
  })
  if (roles.isPending) return <p role="status">Loading roles…</p>
  if (roles.isError) return <p role="alert">Unable to load roles.</p>
  return (
    <fieldset className="space-y-2">
      <legend className="text-sm font-medium">Roles</legend>
      <div className="flex flex-wrap gap-4">
        {roles.data.map((role) => (
          <label
            htmlFor={role}
            key={role}
            className="flex items-center gap-2 text-sm"
          >
            <Checkbox
              id={role}
              checked={value.includes(role)}
              onCheckedChange={(checked) =>
                onChange(
                  checked ? [...value, role] : value.filter((r) => r !== role),
                )
              }
            />
            {roleLabel(role)}
          </label>
        ))}
      </div>
    </fieldset>
  )
}
