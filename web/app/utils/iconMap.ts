import {
  Activity, Baby, BarChart3, CalendarDays, DoorOpen, LogOut, MapPin, ScrollText, ShieldCheck, UserCheck, Users, Circle,
} from 'lucide-vue-next'

const map: Record<string, any> = {
  Activity, Baby, BarChart3, CalendarDays, DoorOpen, LogOut, MapPin, ScrollText, ShieldCheck, UserCheck, Users,
}

export const iconFor = (name: string) => map[name] ?? Circle
