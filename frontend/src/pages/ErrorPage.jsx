import { useLocation, useNavigate } from 'react-router-dom'
import SomethingWentWrong from '../components/SomethingWentWrong.jsx'

function ErrorPage() {
  const location = useLocation()
  const navigate = useNavigate()

  function retryRequest() {
    navigate(location.state?.from || '/dashboard', { replace: true })
  }

  return <SomethingWentWrong onRetry={retryRequest} />
}

export default ErrorPage