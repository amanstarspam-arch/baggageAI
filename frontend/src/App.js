import React, { useState, useEffect, createContext, useContext } from "react";
import "./App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = createContext();

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      fetchUserInfo();
    } else {
      setLoading(false);
    }
  }, [token]);

  const fetchUserInfo = async () => {
    try {
      const response = await axios.get(`${API}/auth/me`);
      setUser(response.data);
    } catch (error) {
      console.error('Auth error:', error);
      logout();
    }
    setLoading(false);
  };

  const login = async (email, password) => {
    try {
      const response = await axios.post(`${API}/auth/login`, { email, password });
      const { user: userData, token: newToken } = response.data;
      
      setUser(userData);
      setToken(newToken);
      localStorage.setItem('token', newToken);
      axios.defaults.headers.common['Authorization'] = `Bearer ${newToken}`;
      
      return { success: true, user: userData };
    } catch (error) {
      return { success: false, error: error.response?.data?.detail || 'Login failed' };
    }
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
  };

  return (
    <AuthContext.Provider value={{ user, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
};

const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

// Login Component
const LoginForm = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    
    const result = await login(email, password);
    
    if (!result.success) {
      setError(result.error);
    }
    
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center">
      <div className="max-w-md w-full bg-white rounded-xl shadow-lg p-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            🧳 Baggage System
          </h1>
          <p className="text-gray-600">Sign in to continue</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Email Address
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              placeholder="Enter your email"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Password
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              placeholder="Enter your password"
            />
          </div>

          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-700 text-sm">{error}</p>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-blue-600 text-white py-3 px-6 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>


      </div>
    </div>
  );
};

// Admin User Management Component
const UserManagement = () => {
  const [users, setUsers] = useState([]);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newUser, setNewUser] = useState({
    email: '',
    password: '',
    name: '',
    role: 'user'
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchUsers();
  }, []);

  const fetchUsers = async () => {
    try {
      const response = await axios.get(`${API}/auth/users`);
      setUsers(response.data);
    } catch (error) {
      console.error('Error fetching users:', error);
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      await axios.post(`${API}/auth/create-user`, newUser);
      setNewUser({ email: '', password: '', name: '', role: 'user' });
      setShowCreateForm(false);
      fetchUsers();
      alert('User created successfully!');
    } catch (error) {
      alert(error.response?.data?.detail || 'Error creating user');
    }
    
    setLoading(false);
  };

  return (
    <div className="bg-white rounded-xl shadow-sm p-6">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold text-gray-900">User Management</h2>
        <button
          onClick={() => setShowCreateForm(!showCreateForm)}
          className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700"
        >
          {showCreateForm ? 'Cancel' : 'Create User'}
        </button>
      </div>

      {showCreateForm && (
        <form onSubmit={handleCreateUser} className="mb-8 p-6 bg-gray-50 rounded-lg">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Email</label>
              <input
                type="email"
                required
                value={newUser.email}
                onChange={(e) => setNewUser({...newUser, email: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Name</label>
              <input
                type="text"
                required
                value={newUser.name}
                onChange={(e) => setNewUser({...newUser, name: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Password</label>
              <input
                type="password"
                required
                value={newUser.password}
                onChange={(e) => setNewUser({...newUser, password: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Role</label>
              <select
                value={newUser.role}
                onChange={(e) => setNewUser({...newUser, role: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              >
                <option value="user">User</option>
                <option value="admin">Admin</option>
              </select>
            </div>
          </div>
          <button
            type="submit"
            disabled={loading}
            className="mt-4 bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 disabled:opacity-50"
          >
            {loading ? 'Creating...' : 'Create User'}
          </button>
        </form>
      )}

      <div className="overflow-x-auto">
        <table className="w-full table-auto">
          <thead>
            <tr className="bg-gray-50">
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Email</th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Name</th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Role</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {users.map((user) => (
              <tr key={user.id}>
                <td className="px-4 py-4 text-sm text-gray-900">{user.email}</td>
                <td className="px-4 py-4 text-sm text-gray-900">{user.name}</td>
                <td className="px-4 py-4 text-sm">
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                    user.role === 'admin' ? 'bg-purple-100 text-purple-800' : 'bg-blue-100 text-blue-800'
                  }`}>
                    {user.role}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// Image Upload Component (Admin Only)
const ImageUpload = ({ onUpload }) => {
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleImageUpload(e.dataTransfer.files[0]);
    }
  };

  const handleImageUpload = async (file) => {
    if (!file || !file.type.startsWith('image/')) {
      alert('Please select a valid image file');
      return;
    }

    setUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('location', 'baggage_claim');

      const response = await axios.post(`${API}/baggage/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      onUpload(response.data);
    } catch (error) {
      console.error('Upload error:', error);
      if (error.response?.status === 403) {
        alert('Admin access required for baggage upload');
      } else {
        alert('Error uploading image. Please try again.');
      }
    }
    setUploading(false);
  };

  return (
    <div 
      className={`border-2 border-dashed rounded-xl p-12 text-center transition-all duration-200 ${
        dragActive 
          ? 'border-blue-500 bg-blue-50' 
          : 'border-gray-300 hover:border-gray-400'
      } ${uploading ? 'opacity-50' : ''}`}
      onDragEnter={handleDrag}
      onDragLeave={handleDrag}
      onDragOver={handleDrag}
      onDrop={handleDrop}
    >
      {uploading ? (
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
      ) : (
        <>
          <div className="mb-4">
            <svg className="mx-auto h-16 w-16 text-gray-400" stroke="currentColor" fill="none" viewBox="0 0 48 48">
              <path d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
          <p className="text-xl font-medium text-gray-900 mb-2">Upload Baggage Image</p>
          <p className="text-gray-500 mb-4">Drag and drop an image here, or click to select</p>
          <input
            type="file"
            accept="image/*"
            onChange={(e) => e.target.files[0] && handleImageUpload(e.target.files[0])}
            className="hidden"
            id="image-upload"
          />
          <label 
            htmlFor="image-upload"
            className="bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700 cursor-pointer inline-block transition-colors"
          >
            Select Image
          </label>
        </>
      )}
    </div>
  );
};

// Passenger Report Form Component
const PassengerReportForm = ({ onSubmit }) => {
  const [formData, setFormData] = useState({
    passenger_name: '',
    contact_info: '',
    description: ''
  });
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    
    try {
      const response = await axios.post(`${API}/reports`, formData);
      onSubmit(response.data);
      setFormData({ passenger_name: '', contact_info: '', description: '' });
    } catch (error) {
      console.error('Error submitting report:', error);
      if (error.response?.status === 401) {
        alert('Please log in to submit a report');
      } else {
        alert('Error submitting report. Please try again.');
      }
    }
    setSubmitting(false);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Passenger Name
        </label>
        <input
          type="text"
          required
          value={formData.passenger_name}
          onChange={(e) => setFormData({...formData, passenger_name: e.target.value})}
          className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          placeholder="Enter your full name"
        />
      </div>
      
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Contact Information
        </label>
        <input
          type="text"
          required
          value={formData.contact_info}
          onChange={(e) => setFormData({...formData, contact_info: e.target.value})}
          className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          placeholder="Email or phone number"
        />
      </div>
      
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Luggage Description
        </label>
        <textarea
          required
          rows={4}
          value={formData.description}
          onChange={(e) => setFormData({...formData, description: e.target.value})}
          className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          placeholder="Describe your luggage in detail (color, brand, size, distinctive features, stickers, etc.)"
        />
      </div>
      
      <button
        type="submit"
        disabled={submitting}
        className="w-full bg-green-600 text-white py-3 px-6 rounded-lg hover:bg-green-700 disabled:opacity-50 transition-colors"
      >
        {submitting ? 'Submitting...' : 'Submit Loss Report'}
      </button>
    </form>
  );
};

// Match Results Component
const MatchResults = ({ matches, reportId }) => {
  const [verifying, setVerifying] = useState(null);
  const { user } = useAuth();

  const handleVerification = async (match, verified) => {
    setVerifying(match.baggage_id);
    try {
      await axios.post(`${API}/matches/verify`, {
        match_id: `${reportId}_${match.baggage_id}`,
        verified: verified,
        verified_by: user.id,
        notes: `Match ${verified ? 'verified' : 'rejected'} with confidence ${match.confidence_score}%`
      });
      
      alert(`Match ${verified ? 'verified' : 'rejected'} successfully!`);
    } catch (error) {
      console.error('Error verifying match:', error);
      if (error.response?.status === 403) {
        alert('Admin access required for verification');
      } else {
        alert('Error processing verification.');
      }
    }
    setVerifying(null);
  };

  if (!matches || matches.length === 0) {
    return (
      <div className="text-center py-8">
        <p className="text-gray-500">No matching baggage found.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h3 className="text-xl font-bold text-gray-900">Potential Matches Found</h3>
      {matches.map((match, index) => (
        <div key={match.baggage_id} className="bg-white border rounded-xl shadow-sm p-6">
          <div className="flex flex-col md:flex-row gap-6">
            <div className="flex-shrink-0">
              <img
                src={`data:image/jpeg;base64,${match.baggage_image}`}
                alt="Found baggage"
                className="w-48 h-48 object-cover rounded-lg"
              />
            </div>
            
            <div className="flex-1">
              <div className="flex items-center justify-between mb-4">
                <h4 className="text-lg font-semibold">Match #{index + 1}</h4>
                <div className={`px-3 py-1 rounded-full text-sm font-medium ${
                  match.confidence_score >= 70 ? 'bg-green-100 text-green-800' :
                  match.confidence_score >= 40 ? 'bg-yellow-100 text-yellow-800' :
                  'bg-red-100 text-red-800'
                }`}>
                  {match.confidence_score.toFixed(1)}% Confidence
                </div>
              </div>
              
              <div className="space-y-3">
                <div>
                  <strong>Location:</strong> {match.location}
                </div>
                
                <div>
                  <strong>AI Analysis:</strong>
                  <ul className="mt-1 ml-4 list-disc text-sm text-gray-600">
                    <li>Type: {match.baggage_features.bag_type || 'Unknown'}</li>
                    <li>Color: {match.baggage_features.primary_color || 'Unknown'}</li>
                    <li>Brand: {match.baggage_features.brand || 'Not detected'}</li>
                    <li>Material: {match.baggage_features.material || 'Unknown'}</li>
                  </ul>
                </div>
                
                <div>
                  <strong>Match Factors:</strong>
                  <ul className="mt-1 ml-4 list-disc text-sm text-green-600">
                    {match.match_factors.map((factor, i) => (
                      <li key={i}>{factor}</li>
                    ))}
                  </ul>
                </div>
                
                {user?.role === 'admin' && (
                  <div className="flex gap-3 pt-4">
                    <button
                      onClick={() => handleVerification(match, true)}
                      disabled={verifying === match.baggage_id}
                      className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 disabled:opacity-50"
                    >
                      {verifying === match.baggage_id ? 'Processing...' : 'Verify Match'}
                    </button>
                    <button
                      onClick={() => handleVerification(match, false)}
                      disabled={verifying === match.baggage_id}
                      className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 disabled:opacity-50"
                    >
                      Reject Match
                    </button>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};

// Dashboard Component
const Dashboard = () => {
  const [baggage, setBaggage] = useState([]);
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const promises = [];
      
      if (user?.role === 'admin') {
        promises.push(axios.get(`${API}/baggage`));
      }
      promises.push(axios.get(`${API}/reports`));
      
      const responses = await Promise.all(promises);
      
      if (user?.role === 'admin') {
        setBaggage(responses[0].data);
        setReports(responses[1].data);
      } else {
        setReports(responses[0].data);
      }
    } catch (error) {
      console.error('Error fetching data:', error);
    }
    setLoading(false);
  };

  if (loading) {
    return <div className="text-center py-8">Loading dashboard...</div>;
  }

  return (
    <div className="space-y-8">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {user?.role === 'admin' && (
          <div className="bg-white p-6 rounded-xl shadow-sm">
            <h3 className="text-xl font-bold mb-4">Unclaimed Baggage</h3>
            <p className="text-3xl font-bold text-blue-600">{baggage.filter(b => b.status === 'unclaimed').length}</p>
            <p className="text-gray-500">Items awaiting identification</p>
          </div>
        )}
        
        <div className="bg-white p-6 rounded-xl shadow-sm">
          <h3 className="text-xl font-bold mb-4">
            {user?.role === 'admin' ? 'All Reports' : 'Your Reports'}
          </h3>
          <p className="text-3xl font-bold text-green-600">{reports.filter(r => r.status === 'open').length}</p>
          <p className="text-gray-500">Open loss reports</p>
        </div>
      </div>
      
      {user?.role === 'admin' && baggage.length > 0 && (
        <div>
          <h3 className="text-xl font-bold mb-4">Recent Baggage</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {baggage.slice(0, 6).map((item) => (
              <div key={item.id} className="bg-white p-4 rounded-lg border">
                <img
                  src={`data:image/jpeg;base64,${item.image_base64}`}
                  alt="Baggage"
                  className="w-full h-32 object-cover rounded mb-2"
                />
                <p className="text-sm font-medium">{item.ai_features.bag_type || 'Unknown'}</p>
                <p className="text-xs text-gray-500">{item.ai_features.primary_color || 'Unknown color'}</p>
              </div>
            ))}
          </div>
        </div>
      )}
      
      {reports.length > 0 && (
        <div>
          <h3 className="text-xl font-bold mb-4">Recent Reports</h3>
          <div className="space-y-4">
            {reports.slice(0, 5).map((report) => (
              <div key={report.id} className="bg-white p-4 rounded-lg border">
                <div className="flex justify-between items-start">
                  <div>
                    <p className="font-medium">{report.passenger_name}</p>
                    <p className="text-sm text-gray-600 line-clamp-2">{report.description}</p>
                  </div>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                    report.status === 'open' ? 'bg-yellow-100 text-yellow-800' : 'bg-green-100 text-green-800'
                  }`}>
                    {report.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

// Main App Component
function App() {
  const { user, logout, loading } = useAuth();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [uploadedBaggage, setUploadedBaggage] = useState(null);
  const [submittedReport, setSubmittedReport] = useState(null);
  const [matches, setMatches] = useState([]);
  const [searchingMatches, setSearchingMatches] = useState(false);

  const handleBaggageUpload = (baggage) => {
    setUploadedBaggage(baggage);
    alert('Baggage image processed successfully!');
  };

  const handleReportSubmit = async (report) => {
    setSubmittedReport(report);
    setSearchingMatches(true);
    
    try {
      const response = await axios.get(`${API}/reports/${report.id}/matches`);
      setMatches(response.data);
    } catch (error) {
      console.error('Error finding matches:', error);
      alert('Error searching for matches.');
    }
    setSearchingMatches(false);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (!user) {
    return <LoginForm />;
  }

  const getAvailableTabs = () => {
    const baseTabs = [
      { id: 'dashboard', name: 'Dashboard', icon: '📊' },
      { id: 'report', name: 'Loss Report', icon: '📝' }
    ];

    if (user.role === 'admin') {
      return [
        { id: 'upload', name: 'Upload Baggage', icon: '📤' },
        ...baseTabs,
        { id: 'users', name: 'Users', icon: '👥' }
      ];
    }

    return baseTabs;
  };

  const tabs = getAvailableTabs();

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-4xl font-bold text-gray-900 mb-2">
              AI Baggage Matching System
            </h1>
            <p className="text-gray-600">
              Welcome back, {user.name} ({user.role})
            </p>
          </div>
          <button
            onClick={logout}
            className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700"
          >
            Logout
          </button>
        </div>

        {/* Navigation */}
        <div className="flex justify-center mb-8">
          <div className="bg-white rounded-xl p-1 shadow-sm">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-6 py-3 rounded-lg font-medium transition-all ${
                  activeTab === tab.id
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                <span className="mr-2">{tab.icon}</span>
                {tab.name}
              </button>
            ))}
          </div>
        </div>

        {/* Content */}
        <div className="max-w-4xl mx-auto">
          {activeTab === 'upload' && user.role === 'admin' && (
            <div className="bg-white rounded-xl shadow-sm p-8">
              <h2 className="text-2xl font-bold text-gray-900 mb-6 text-center">
                Process Unclaimed Baggage
              </h2>
              <ImageUpload onUpload={handleBaggageUpload} />
              
              {uploadedBaggage && (
                <div className="mt-8 p-6 bg-green-50 rounded-lg">
                  <h3 className="text-lg font-semibold text-green-800 mb-3">
                    Processing Complete ✅
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <img
                        src={`data:image/jpeg;base64,${uploadedBaggage.image_base64}`}
                        alt="Uploaded baggage"
                        className="w-full h-48 object-cover rounded-lg"
                      />
                    </div>
                    <div>
                      <h4 className="font-medium mb-2">AI Analysis Results:</h4>
                      <ul className="text-sm space-y-1">
                        <li><strong>Type:</strong> {uploadedBaggage.ai_features.bag_type || 'Unknown'}</li>
                        <li><strong>Color:</strong> {uploadedBaggage.ai_features.primary_color || 'Unknown'}</li>
                        <li><strong>Brand:</strong> {uploadedBaggage.ai_features.brand || 'Not detected'}</li>
                        <li><strong>Material:</strong> {uploadedBaggage.ai_features.material || 'Unknown'}</li>
                        <li><strong>Size:</strong> {uploadedBaggage.ai_features.size || 'Unknown'}</li>
                      </ul>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === 'report' && (
            <div className="bg-white rounded-xl shadow-sm p-8">
              <h2 className="text-2xl font-bold text-gray-900 mb-6 text-center">
                Submit Loss Report
              </h2>
              <PassengerReportForm onSubmit={handleReportSubmit} />
              
              {submittedReport && (
                <div className="mt-8">
                  <div className="p-6 bg-blue-50 rounded-lg mb-6">
                    <h3 className="text-lg font-semibold text-blue-800 mb-2">
                      Report Submitted ✅
                    </h3>
                    <p className="text-blue-700">
                      Searching for potential matches using AI analysis...
                    </p>
                  </div>
                  
                  {searchingMatches ? (
                    <div className="text-center py-8">
                      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
                      <p>Analyzing baggage database...</p>
                    </div>
                  ) : (
                    <MatchResults matches={matches} reportId={submittedReport.id} />
                  )}
                </div>
              )}
            </div>
          )}

          {activeTab === 'dashboard' && (
            <div className="bg-white rounded-xl shadow-sm p-8">
              <h2 className="text-2xl font-bold text-gray-900 mb-6 text-center">
                System Dashboard
              </h2>
              <Dashboard />
            </div>
          )}

          {activeTab === 'users' && user.role === 'admin' && (
            <UserManagement />
          )}
        </div>

        {/* Footer */}
        <div className="text-center mt-16 text-gray-500">
          <p>Powered by AI vision technology and machine learning</p>
        </div>
      </div>
    </div>
  );
}

// Wrap App with Auth Provider
function AppWrapper() {
  return (
    <AuthProvider>
      <App />
    </AuthProvider>
  );
}

export default AppWrapper;