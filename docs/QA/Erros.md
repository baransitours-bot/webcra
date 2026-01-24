

Client relation : in edit page adding a family memeber 
# Illuminate\Database\QueryException - Internal Server Error

SQLSTATE[23000]: Integrity constraint violation: 19 NOT NULL constraint failed: family_members.relationship_type (Connection: sqlite, SQL: insert into "family_members" ("first_name", "last_name", "date_of_birth", "nationality", "passport_number", "client_id", "updated_at", "created_at") values (Habbib Allah, Soliman, 2024-03-06 00:00:00, JP, 202520, 4, 2026-01-06 14:51:25, 2026-01-06 14:51:25))

PHP 8.4.16
Laravel 12.44.0
pathwise.test

## Stack Trace

0 - vendor\laravel\framework\src\Illuminate\Database\Connection.php:826
1 - vendor\laravel\framework\src\Illuminate\Database\Connection.php:780
2 - vendor\laravel\framework\src\Illuminate\Database\Connection.php:559
3 - vendor\laravel\framework\src\Illuminate\Database\Connection.php:523
4 - vendor\laravel\framework\src\Illuminate\Database\Query\Processors\Processor.php:32
5 - vendor\laravel\framework\src\Illuminate\Database\Query\Builder.php:3853
6 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Builder.php:2235
7 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Model.php:1436
8 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Model.php:1401
9 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Model.php:1240
10 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Relations\HasOneOrMany.php:318
11 - vendor\filament\tables\src\Actions\CreateAction.php:86
12 - vendor\filament\support\src\Concerns\EvaluatesClosures.php:35
13 - vendor\filament\actions\src\Concerns\CanCustomizeProcess.php:23
14 - vendor\filament\tables\src\Actions\CreateAction.php:49
15 - vendor\filament\support\src\Concerns\EvaluatesClosures.php:35
16 - vendor\filament\actions\src\MountableAction.php:41
17 - vendor\filament\tables\src\Actions\Action.php:168
18 - vendor\filament\tables\src\Concerns\HasActions.php:111
19 - vendor\laravel\framework\src\Illuminate\Container\BoundMethod.php:36
20 - vendor\laravel\framework\src\Illuminate\Container\Util.php:43
21 - vendor\laravel\framework\src\Illuminate\Container\BoundMethod.php:96
22 - vendor\laravel\framework\src\Illuminate\Container\BoundMethod.php:35
23 - vendor\livewire\livewire\src\Wrapped.php:23
24 - vendor\livewire\livewire\src\Mechanisms\HandleComponents\HandleComponents.php:492
25 - vendor\livewire\livewire\src\Mechanisms\HandleComponents\HandleComponents.php:101
26 - vendor\livewire\livewire\src\LivewireManager.php:102
27 - vendor\livewire\livewire\src\Mechanisms\HandleRequests\HandleRequests.php:94
28 - vendor\laravel\framework\src\Illuminate\Routing\ControllerDispatcher.php:46
29 - vendor\laravel\framework\src\Illuminate\Routing\Route.php:265
30 - vendor\laravel\framework\src\Illuminate\Routing\Route.php:211
31 - vendor\laravel\framework\src\Illuminate\Routing\Router.php:822
32 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:180
33 - vendor\laravel\boost\src\Middleware\InjectBoost.php:22
34 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
35 - vendor\laravel\framework\src\Illuminate\Routing\Middleware\SubstituteBindings.php:50
36 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
37 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Middleware\VerifyCsrfToken.php:87
38 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
39 - vendor\laravel\framework\src\Illuminate\View\Middleware\ShareErrorsFromSession.php:48
40 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
41 - vendor\laravel\framework\src\Illuminate\Session\Middleware\StartSession.php:120
42 - vendor\laravel\framework\src\Illuminate\Session\Middleware\StartSession.php:63
43 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
44 - vendor\laravel\framework\src\Illuminate\Cookie\Middleware\AddQueuedCookiesToResponse.php:36
45 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
46 - vendor\laravel\framework\src\Illuminate\Cookie\Middleware\EncryptCookies.php:74
47 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
48 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:137
49 - vendor\laravel\framework\src\Illuminate\Routing\Router.php:821
50 - vendor\laravel\framework\src\Illuminate\Routing\Router.php:800
51 - vendor\laravel\framework\src\Illuminate\Routing\Router.php:764
52 - vendor\laravel\framework\src\Illuminate\Routing\Router.php:753
53 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Kernel.php:200
54 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:180
55 - vendor\livewire\livewire\src\Features\SupportDisablingBackButtonCache\DisableBackButtonCacheMiddleware.php:19
56 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
57 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Middleware\ConvertEmptyStringsToNull.php:27
58 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
59 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Middleware\TrimStrings.php:47
60 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
61 - vendor\laravel\framework\src\Illuminate\Http\Middleware\ValidatePostSize.php:27
62 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
63 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Middleware\PreventRequestsDuringMaintenance.php:109
64 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
65 - vendor\laravel\framework\src\Illuminate\Http\Middleware\HandleCors.php:48
66 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
67 - vendor\laravel\framework\src\Illuminate\Http\Middleware\TrustProxies.php:58
68 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
69 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Middleware\InvokeDeferredCallbacks.php:22
70 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
71 - vendor\laravel\framework\src\Illuminate\Http\Middleware\ValidatePathEncoding.php:26
72 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
73 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:137
74 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Kernel.php:175
75 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Kernel.php:144
76 - vendor\laravel\framework\src\Illuminate\Foundation\Application.php:1220
77 - public\index.php:20
78 - C:\Program Files\Herd\resources\app.asar.unpacked\resources\valet\server.php:139

## Request

POST /livewire/update

## Headers

* **cookie**: remember_web_59ba36addc2b2f9401580f014c7f58ea4e30989d=eyJpdiI6IndYRURXMENCZFc5UEppaEhNRVZ3MEE9PSIsInZhbHVlIjoiRUhxVVc5VkVxR0tPS0NIQkdnN0IzUmc0Q1VOMEcwUHhvSHlOT3dwUEN5WlR4T0k3cy9PTENqSk1zK0NMbnFCWTE1d2p3MC82aXV5T0dGeEFUc3UwcjZKelE4VzZLOFBhMlhVVllBWVV4c2RLVzNYS0M2My9sRXh0bDlIbXg0bkxVUUJNMk5Pb2E3QkhnWTZlcXI1eVN2dnRJT3VQVWZzWkNZTlNzZFkwWmUxa0NhRUtNRUNwMEZ1RXNmYk5JcHRpZ1pwQXpxR3J5WGc4T1RVWDlkeWx1Nlpvbmp1eDR4eUNQSHU3MlFJb0U0QT0iLCJtYWMiOiJjYmRiNTQ4MmU2M2QxMTA4YThjNzY1NTI4NmE4OTc5Mjc5NTAzYzUzNDA3MThlN2ExNzYyOWFiYzBkM2IyNzI3IiwidGFnIjoiIn0%3D; XSRF-TOKEN=eyJpdiI6InhiWDMrVytnVjl0TFNMeXh4UHowVFE9PSIsInZhbHVlIjoiVForQjFoVm5KQWlvM2d0RXJNckl0R2tPaXozQ2dpZkVRbEU4YnVmMVp6b1pVZFVDajhUVnZSUHJoT3hXbkpyM2tBZk1ndnlKTXBETS9uVHFXTTlJZmp5VXZBS1U3b3dMbXFDNFErSVdaNm01a1Jwak9oR3B1RW9lVS8zcDRkNXMiLCJtYWMiOiI1NzAwY2UwNDIzNzJjM2E4OTRiYTcwZDdiZWJhNGViMGNiOWViY2UxZTQ2OWVkMzIzNjI4ODMzNWY5MTM3NTk4IiwidGFnIjoiIn0%3D; laravel-session=eyJpdiI6IitzVSs3TWlXejBtU3BBWEtkOG9kdWc9PSIsInZhbHVlIjoibVRUWi95azJjaTVxb3RyaXRSN2puYUxKQTJDWE1pZ0xXdDRNTjJaSWlhYlZDVVg3c0VjYk0zMnNhaXM2R1FrbG9MOTAzaThzblp4SjBRU1R1SHBWUGZYdVlRZUsyV080Mk85Q1o4NUtGMTk5ZEhRTW10czBIWmFHSmpJWGQvbkwiLCJtYWMiOiJmZjVhYWMyYWI5NmQ3Njk3MmI5M2E3MjM3MzNiOTM4ZjAxM2IzM2VkMmVjN2RlZDczMGMxNzg3NTIyM2U0OWU5IiwidGFnIjoiIn0%3D
* **accept-language**: ar-PS,ar;q=0.9,en-US;q=0.8,en;q=0.7
* **accept-encoding**: gzip, deflate
* **referer**: http://pathwise.test/admin/clients/4/edit
* **origin**: http://pathwise.test
* **accept**: */*
* **x-livewire**: 
* **content-type**: application/json
* **user-agent**: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36
* **content-length**: 3009
* **connection**: keep-alive
* **host**: pathwise.test

## Route Context

controller: Livewire\Mechanisms\HandleRequests\HandleRequests@handleUpdate
route name: livewire.update
middleware: web

## Route Parameters

No route parameter data available.

## Database Queries

* sqlite - select * from "sessions" where "id" = 'YUgQoxKold7RDxH4xNZ2BGzdVrzjvdpVpBaWJT6H' limit 1 (0.69 ms)
* sqlite - select * from "users" where "id" = 1 limit 1 (0.17 ms)
* sqlite - select * from "clients" where "clients"."id" = 4 limit 1 (0.13 ms)
* sqlite - select * from "cache" where "key" in ('laravel-cache-spatie.permission.cache') (0.14 ms)


-----


# BadMethodCallException - Internal Server Error

Call to undefined method App\Models\Case_::documentable()

PHP 8.4.16
Laravel 12.44.0
pathwise.test

## Stack Trace

<!--[if BLOCK]><![endif]-->0 - vendor\laravel\framework\src\Illuminate\Support\Traits\ForwardsCalls.php:67
1 - vendor\laravel\framework\src\Illuminate\Support\Traits\ForwardsCalls.php:36
2 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Model.php:2540
3 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:1118
4 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Relations\Relation.php:119
5 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:1117
6 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:46
7 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:172
8 - app\Filament\Widgets\StatsOverviewWidget.php:68
9 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:285
10 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Builder.php:1602
11 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:68
12 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:172
13 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:290
14 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Builder.php:355
15 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Builder.php:395
16 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:280
17 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Builder.php:355
18 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:278
19 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:50
20 - vendor\laravel\framework\src\Illuminate\Database\Eloquent\Concerns\QueriesRelationships.php:172
21 - app\Filament\Widgets\StatsOverviewWidget.php:66
22 - vendor\filament\widgets\src\StatsOverviewWidget.php:47
23 - vendor\filament\widgets\src\StatsOverviewWidget.php:29
24 - vendor\filament\widgets\resources\views\stats-overview-widget.blade.php:1
25 - vendor\livewire\livewire\src\Mechanisms\ExtendBlade\ExtendedCompilerEngine.php:37
26 - vendor\livewire\livewire\src\Mechanisms\ExtendBlade\ExtendedCompilerEngine.php:38
27 - vendor\laravel\framework\src\Illuminate\View\Engines\CompilerEngine.php:76
28 - vendor\livewire\livewire\src\Mechanisms\ExtendBlade\ExtendedCompilerEngine.php:16
29 - vendor\laravel\framework\src\Illuminate\View\View.php:208
30 - vendor\laravel\framework\src\Illuminate\View\View.php:191
31 - vendor\laravel\framework\src\Illuminate\View\View.php:160
32 - vendor\livewire\livewire\src\Mechanisms\HandleComponents\HandleComponents.php:259
33 - vendor\livewire\livewire\src\Mechanisms\HandleComponents\HandleComponents.php:303
34 - vendor\livewire\livewire\src\Mechanisms\HandleComponents\HandleComponents.php:251
35 - vendor\livewire\livewire\src\Mechanisms\HandleComponents\HandleComponents.php:104
36 - vendor\livewire\livewire\src\LivewireManager.php:102
37 - vendor\livewire\livewire\src\Mechanisms\HandleRequests\HandleRequests.php:94
38 - vendor\laravel\framework\src\Illuminate\Routing\ControllerDispatcher.php:46
39 - vendor\laravel\framework\src\Illuminate\Routing\Route.php:265
40 - vendor\laravel\framework\src\Illuminate\Routing\Route.php:211
41 - vendor\laravel\framework\src\Illuminate\Routing\Router.php:822
42 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:180
43 - vendor\laravel\boost\src\Middleware\InjectBoost.php:22
44 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
45 - vendor\laravel\framework\src\Illuminate\Routing\Middleware\SubstituteBindings.php:50
46 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
47 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Middleware\VerifyCsrfToken.php:87
48 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
49 - vendor\laravel\framework\src\Illuminate\View\Middleware\ShareErrorsFromSession.php:48
50 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
51 - vendor\laravel\framework\src\Illuminate\Session\Middleware\StartSession.php:120
52 - vendor\laravel\framework\src\Illuminate\Session\Middleware\StartSession.php:63
53 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
54 - vendor\laravel\framework\src\Illuminate\Cookie\Middleware\AddQueuedCookiesToResponse.php:36
55 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
56 - vendor\laravel\framework\src\Illuminate\Cookie\Middleware\EncryptCookies.php:74
57 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
58 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:137
59 - vendor\laravel\framework\src\Illuminate\Routing\Router.php:821
60 - vendor\laravel\framework\src\Illuminate\Routing\Router.php:800
61 - vendor\laravel\framework\src\Illuminate\Routing\Router.php:764
62 - vendor\laravel\framework\src\Illuminate\Routing\Router.php:753
63 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Kernel.php:200
64 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:180
65 - vendor\livewire\livewire\src\Features\SupportDisablingBackButtonCache\DisableBackButtonCacheMiddleware.php:19
66 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
67 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Middleware\ConvertEmptyStringsToNull.php:27
68 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
69 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Middleware\TrimStrings.php:47
70 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
71 - vendor\laravel\framework\src\Illuminate\Http\Middleware\ValidatePostSize.php:27
72 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
73 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Middleware\PreventRequestsDuringMaintenance.php:109
74 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
75 - vendor\laravel\framework\src\Illuminate\Http\Middleware\HandleCors.php:48
76 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
77 - vendor\laravel\framework\src\Illuminate\Http\Middleware\TrustProxies.php:58
78 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
79 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Middleware\InvokeDeferredCallbacks.php:22
80 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
81 - vendor\laravel\framework\src\Illuminate\Http\Middleware\ValidatePathEncoding.php:26
82 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:219
83 - vendor\laravel\framework\src\Illuminate\Pipeline\Pipeline.php:137
84 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Kernel.php:175
85 - vendor\laravel\framework\src\Illuminate\Foundation\Http\Kernel.php:144
86 - vendor\laravel\framework\src\Illuminate\Foundation\Application.php:1220
87 - public\index.php:20
88 - C:\Program Files\Herd\resources\app.asar.unpacked\resources\valet\server.php:139
<!--[if ENDBLOCK]><![endif]-->
## Request

POST /livewire/update

## Headers

<!--[if BLOCK]><![endif]-->* **cookie**: remember_web_59ba36addc2b2f9401580f014c7f58ea4e30989d=eyJpdiI6IndYRURXMENCZFc5UEppaEhNRVZ3MEE9PSIsInZhbHVlIjoiRUhxVVc5VkVxR0tPS0NIQkdnN0IzUmc0Q1VOMEcwUHhvSHlOT3dwUEN5WlR4T0k3cy9PTENqSk1zK0NMbnFCWTE1d2p3MC82aXV5T0dGeEFUc3UwcjZKelE4VzZLOFBhMlhVVllBWVV4c2RLVzNYS0M2My9sRXh0bDlIbXg0bkxVUUJNMk5Pb2E3QkhnWTZlcXI1eVN2dnRJT3VQVWZzWkNZTlNzZFkwWmUxa0NhRUtNRUNwMEZ1RXNmYk5JcHRpZ1pwQXpxR3J5WGc4T1RVWDlkeWx1Nlpvbmp1eDR4eUNQSHU3MlFJb0U0QT0iLCJtYWMiOiJjYmRiNTQ4MmU2M2QxMTA4YThjNzY1NTI4NmE4OTc5Mjc5NTAzYzUzNDA3MThlN2ExNzYyOWFiYzBkM2IyNzI3IiwidGFnIjoiIn0%3D; XSRF-TOKEN=eyJpdiI6ImlYTmxVdWVsK2RPZW0yUElzNWd1ZHc9PSIsInZhbHVlIjoiQTduekd6T3pUSlRTSHhTbUEwdnlWNzNORWRybUxKZ09HcHZGQ0x0OWFzUlB3VjBoM05TUHA3TFRackQzd3Y2MWNUaVZSZUE1UW5SY3phWTlBNGNKbG1EZDJ0VjVEMDRwR2xNSXdVSTlCZitSekVtNzBpN0hyRTNSTEtmZUxJVTAiLCJtYWMiOiJjMzc4ZmFiZjVmOGIwY2IzMGQxNDgxNzhlZjgxNDhiYWUzYjY0OTQwNThmN2ZkNTk0ZDUwMWI0Y2FhNTYzZDZkIiwidGFnIjoiIn0%3D; laravel-session=eyJpdiI6IjdNRzkwQXJRVlU3SzB4S3hHQ2VFRGc9PSIsInZhbHVlIjoiMjl1bTFNNXFvSk1DRWQwT2RXRHhJakNQeCtES3oxNy82MHlRWlBoNmFtanBjNGNCL2hWM0xQUWxlUytHT1dUZ1pEMjAzYzRWQXN1R2tjeE5CejJMdEZOKzhqVVU3b3dSSjVhMWU5RWJnS05iM2F0WThpTWpBeFo5ZldYV1NoUWEiLCJtYWMiOiJkZjhkNzVkMTUzZjZhM2VjYTBiZTZhYzAwNmM3YzI3NTBlYTZkY2NmOWFlNGQ2N2QwZDY4MjVhOTZkZDBlZTlmIiwidGFnIjoiIn0%3D
* **accept-language**: ar-PS,ar;q=0.9,en-US;q=0.8,en;q=0.7
* **accept-encoding**: gzip, deflate
* **referer**: http://pathwise.test/admin
* **origin**: http://pathwise.test
* **accept**: */*
* **x-livewire**: 
* **content-type**: application/json
* **user-agent**: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36
* **content-length**: 841
* **connection**: keep-alive
* **host**: pathwise.test
<!--[if ENDBLOCK]><![endif]-->
## Route Context

<!--[if BLOCK]><![endif]-->controller: Livewire\Mechanisms\HandleRequests\HandleRequests@handleUpdate
route name: livewire.update
middleware: web
<!--[if ENDBLOCK]><![endif]-->
## Route Parameters

<!--[if BLOCK]><![endif]-->No route parameter data available.
<!--[if ENDBLOCK]><![endif]-->
## Database Queries

<!--[if BLOCK]><![endif]-->* sqlite - select * from "sessions" where "id" = 'YUgQoxKold7RDxH4xNZ2BGzdVrzjvdpVpBaWJT6H' limit 1 (0.78 ms)
* sqlite - select * from "users" where "id" = 1 limit 1 (0.15 ms)
* sqlite - select count(*) as aggregate from "clients" where "clients"."deleted_at" is null (0.12 ms)
* sqlite - select count(*) as aggregate from "clients" where "created_at" >= '2025-12-06 20:17:25' and "clients"."deleted_at" is null (0.13 ms)
* sqlite - select count(*) as aggregate from "clients" where "created_at" between '2025-11-06 20:17:25' and '2025-12-06 20:17:25' and "clients"."deleted_at" is null (0.13 ms)
* sqlite - select count(*) as aggregate from "cases" where "status" not in ('closed', 'rejected') and "cases"."deleted_at" is null (0.11 ms)
* sqlite - select count(*) as aggregate from "cases" where "status" not in ('closed', 'rejected') and "updated_at" >= '2025-12-30 20:17:25' and "cases"."deleted_at" is null (0.1 ms)
* sqlite - select count(*) as aggregate from "cases" where "status" not in ('closed', 'rejected') and "updated_at" between '2025-12-23 20:17:25' and '2025-12-30 20:17:25' and "cases"."deleted_at" is null (0.1 ms)
* sqlite - select count(*) as aggregate from "cases" where "status" = 'approved' and strftime('%m', "decision_date") = cast('01' as text) and strftime('%Y', "decision_date") = cast(2026 as text) and "cases"."deleted_at" is null (0.69 ms)
* sqlite - select count(*) as aggregate from "cases" where "status" = 'approved' and strftime('%m', "decision_date") = cast('12' as text) and strftime('%Y', "decision_date") = cast(2025 as text) and "cases"."deleted_at" is null (2.39 ms)
* sqlite - select count(*) as aggregate from "documents" where "verification_status" = 'pending' and "documents"."deleted_at" is null (15.61 ms)
* sqlite - select distinct "documentable_type" from "documents" (0.14 ms)
<!--[if ENDBLOCK]><![endif]-->