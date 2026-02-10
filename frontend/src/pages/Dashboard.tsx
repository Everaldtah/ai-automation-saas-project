import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { dashboardApi } from '@/lib/api';
import { DashboardData, RecentActivity } from '@/types';
import { 
  TrendingUp, TrendingDown, Mail, FileText, Users, PoundSterling,
  RefreshCw, Loader2, Brain, Activity
} from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const fetchData = async () => {
    try {
      const response = await dashboardApi.getData();
      setData(response.data);
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleRefresh = () => {
    setRefreshing(true);
    fetchData();
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-slate-400" />
      </div>
    );
  }

  const stats = data?.stats;

  const StatCard = ({ 
    title, 
    value, 
    change, 
    icon: Icon,
    prefix = ''
  }: { 
    title: string; 
    value: number; 
    change: number; 
    icon: any;
    prefix?: string;
  }) => (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>
        <Icon className="h-4 w-4 text-slate-500" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">
          {prefix}{value.toLocaleString()}
        </div>
        <div className="flex items-center text-xs">
          {change >= 0 ? (
            <>
              <TrendingUp className="mr-1 h-3 w-3 text-green-500" />
              <span className="text-green-500">+{change}%</span>
            </>
          ) : (
            <>
              <TrendingDown className="mr-1 h-3 w-3 text-red-500" />
              <span className="text-red-500">{change}%</span>
            </>
          )}
          <span className="text-slate-500 ml-1">from last month</span>
        </div>
      </CardContent>
    </Card>
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Dashboard</h1>
          <p className="text-slate-600 mt-1">Overview of your business automation</p>
        </div>
        <Button 
          variant="outline" 
          onClick={handleRefresh}
          disabled={refreshing}
        >
          {refreshing ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <RefreshCw className="h-4 w-4" />
          )}
          <span className="ml-2">Refresh</span>
        </Button>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total Revenue"
          value={stats?.total_revenue || 0}
          change={stats?.revenue_change || 0}
          icon={PoundSterling}
          prefix="£"
        />
        <StatCard
          title="Emails Handled"
          value={stats?.emails_handled || 0}
          change={stats?.emails_change || 0}
          icon={Mail}
        />
        <StatCard
          title="Invoices Sent"
          value={stats?.invoices_sent || 0}
          change={stats?.invoices_change || 0}
          icon={FileText}
        />
        <StatCard
          title="Total Contacts"
          value={stats?.total_contacts || 0}
          change={stats?.contacts_change || 0}
          icon={Users}
        />
      </div>

      {/* Main Content */}
      <Tabs defaultValue="overview" className="space-y-4">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="activity">AI Activity</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {/* Revenue Chart */}
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Revenue Overview</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="h-[300px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data?.revenue_chart || []}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis 
                        dataKey="date" 
                        tickFormatter={(value) => new Date(value).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })}
                      />
                      <YAxis 
                        tickFormatter={(value) => `£${value}`}
                      />
                      <Tooltip 
                        formatter={(value: number) => [`£${value.toFixed(2)}`, 'Revenue']}
                        labelFormatter={(label) => new Date(label).toLocaleDateString()}
                      />
                      <Line 
                        type="monotone" 
                        dataKey="revenue" 
                        stroke="#3b82f6" 
                        strokeWidth={2}
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>

            {/* Quick Actions */}
            <Card>
              <CardHeader>
                <CardTitle>Quick Actions</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                <Button className="w-full justify-start" variant="outline">
                  <Mail className="mr-2 h-4 w-4" />
                  Check New Emails
                </Button>
                <Button className="w-full justify-start" variant="outline">
                  <FileText className="mr-2 h-4 w-4" />
                  Create Invoice
                </Button>
                <Button className="w-full justify-start" variant="outline">
                  <Users className="mr-2 h-4 w-4" />
                  Add Contact
                </Button>
                <Button className="w-full justify-start" variant="outline">
                  <Brain className="mr-2 h-4 w-4" />
                  Generate Report
                </Button>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="activity">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center">
                <Activity className="mr-2 h-5 w-5" />
                Recent AI Activity
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {data?.recent_activities?.map((activity: RecentActivity) => (
                  <div 
                    key={activity.id} 
                    className="flex items-start space-x-4 p-4 rounded-lg bg-slate-50"
                  >
                    <div className="flex-1">
                      <div className="flex items-center space-x-2">
                        <Badge variant="secondary">
                          {activity.activity_type}
                        </Badge>
                        <span className="text-sm text-slate-500">
                          {new Date(activity.created_at).toLocaleString()}
                        </span>
                      </div>
                      <p className="mt-2 text-sm text-slate-700">
                        {activity.description}
                      </p>
                      {activity.ai_thinking && (
                        <div className="mt-2 p-3 bg-slate-100 rounded text-xs text-slate-600 font-mono">
                          <span className="font-semibold">AI Thinking:</span>
                          <pre className="mt-1 whitespace-pre-wrap">
                            {activity.ai_thinking.substring(0, 200)}...
                          </pre>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                
                {!data?.recent_activities?.length && (
                  <div className="text-center py-8 text-slate-500">
                    <Activity className="mx-auto h-12 w-12 mb-4 opacity-50" />
                    <p>No recent activity</p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
