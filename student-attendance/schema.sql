create table if not exists public.students (
    id uuid primary key default gen_random_uuid(),
    name text not null check (char_length(trim(name)) between 1 and 100),
    class_name text not null check (char_length(trim(class_name)) between 1 and 60),
    created_at timestamptz not null default now()
);

create table if not exists public.attendance (
    student_id uuid not null references public.students(id) on delete cascade,
    attendance_date date not null,
    status text not null check (status in ('present', 'absent')),
    updated_at timestamptz not null default now(),
    primary key (student_id, attendance_date)
);

alter table public.students enable row level security;
alter table public.attendance enable row level security;

revoke all on table public.students, public.attendance from anon, authenticated;
grant all on table public.students, public.attendance to service_role;
